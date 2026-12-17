import { ref, watch, onBeforeUnmount } from 'vue';
import { ClassroomRecorder } from './classroomRecorder.js';
import { createClassroomPainter } from './classroomCompositor.js';
import { saveClassroomRecording } from './classroomRecordingStore.js';
import { uploadClassroomRecording } from './classroomRecordingApi.js';

export function useClassroomRecording({state, room, getUserId, snapshot, wallMs, audioStream}) {
  const enabled=ref(true), phase=ref('idle'), result=ref(null), previewOpen=ref(false),
    error=ref(''), saved=ref(false), saving=ref(false), url=ref('');
  let recorder, starting=false, owner, disposed=false;
  function releaseUrl(){if(url.value)URL.revokeObjectURL(url.value);url.value='';}
  watch(state, async value=>{
    if (['paused','disconnected','connecting'].includes(value)) {
      if(room.value?.study_attempt && recorder){recorder.stop();recorder=null;}
      else recorder?.pause();
    }
    if (['finishing','ended'].includes(value)) recorder?.stop();
    if (!['listening','speaking'].includes(value) || !enabled.value || starting || disposed) return;
    if (recorder) {
      try {await recorder.resume();} catch {error.value='录像恢复失败，课堂可继续。';recorder.stop();}
      return;
    }
    starting=true; error.value=''; saved.value=false;
    owner={origin:location.origin,userId:getUserId(),sessionId:room.value.session_id,study:Boolean(room.value.study_attempt)};
    const studyOwner = room.value.study_attempt ? {...owner,partId:crypto.randomUUID()} : null;
    const current=recorder=new ClassroomRecorder({paint:createClassroomPainter(snapshot),getWallMs:wallMs,
      durationSeconds:room.value.duration_seconds,
      getAudioStream:audioStream,onState:value=>{phase.value=value;},onError:value=>{error.value=value;},
      onResult:value=>{
        if (studyOwner) {
          value.partId=studyOwner.partId;
          saveClassroomRecording(studyOwner.origin,studyOwner.userId,studyOwner.sessionId,value.blob,value)
            .then(()=>{if(!disposed && result.value?.partId===value.partId)saved.value=true;})
            .catch(e=>{if(!disposed)error.value=e.message;});
        }
        if(disposed)return;
        result.value=value;releaseUrl();url.value=URL.createObjectURL(value.blob);
        if(!studyOwner) {previewOpen.value=true;void save();}
      }});
    try {
      await current.start();
      if(disposed)current.dispose();
      else if (!['listening','speaking'].includes(state.value)) {
        if(['finishing','ended'].includes(state.value))current.stop(); else current.pause();
      }
    } catch(e){error.value=e.message;current.dispose();phase.value='failed';}
    finally {starting=false;}
  });
  async function save() {
    if (!result.value || saving.value) return;
    if (getUserId()!==owner.userId) {error.value='登录用户已改变，不能保存到其他账户。';return;}
    saving.value=true;error.value='';
    try {
      const {blob,...meta}=result.value;
      let localError;
      try {await saveClassroomRecording(owner.origin,owner.userId,owner.sessionId,blob,meta);}
      catch(e){localError=e;}
      if(owner.study){if(localError)throw localError;}
      else await uploadClassroomRecording(owner.sessionId,blob,meta);
      saved.value=true;
    } catch(e){error.value=e.response?.data?.message || (owner.study?e.message:'服务器保存失败，可重试保存或先下载视频；本次报告仍可查看。');}
    finally {saving.value=false;}
  }
  function download() {
    if(!url.value)return;
    const a=document.createElement('a');a.href=url.value;a.download=result.value.filename;a.click();
  }
  function discard() {
    if(result.value && !saved.value && !window.confirm('放弃这段未保存录像？此操作无法恢复。'))return;
    releaseUrl();result.value=null;previewOpen.value=false;
  }
  const hasUnsaved=()=>Boolean((recorder && !['preview','failed'].includes(phase.value)) || (result.value && !saved.value));
  watch(getUserId,id=>{
    if(owner && id!==owner.userId){recorder?.dispose();releaseUrl();result.value=null;previewOpen.value=false;
      phase.value='failed';enabled.value=false;error.value='登录状态已改变，未保存录像已释放。';}
  });
  function beforeUnload(event){if(hasUnsaved()){event.preventDefault();event.returnValue='';}}
  window.addEventListener('beforeunload',beforeUnload);
  onBeforeUnmount(()=>{disposed=true;recorder?.dispose();releaseUrl();window.removeEventListener('beforeunload',beforeUnload);});
  return {enabled,phase,result,previewOpen,error,saved,saving,url,save,download,discard,hasUnsaved,
    pause:()=>recorder?.pause(),stop:()=>recorder?.stop()};
}
