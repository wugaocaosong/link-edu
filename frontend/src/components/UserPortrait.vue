<script setup>
import { ref, watch } from 'vue'
import { api } from '../services/api'
const props=defineProps({url:String,initial:String})
const image=ref('')
watch(() => props.url, async (url, old, onCleanup) => {
  image.value=''
  if (!url?.startsWith('/api/profile/avatar?')) return
  const controller=new AbortController()
  let objectUrl
  onCleanup(()=>{controller.abort();if(objectUrl) URL.revokeObjectURL(objectUrl)})
  try {
    const {data}=await api.get(url.slice(4),{responseType:'blob',signal:controller.signal,skipBusy:true})
    if (!controller.signal.aborted) image.value=objectUrl=URL.createObjectURL(data)
  } catch { /* Initials remain available while offline. */ }
},{immediate:true})
</script>
<template><b class="user-portrait"><img v-if="image" :src="image" alt="" @error="image=''"><template v-else>{{ initial }}</template></b></template>
<style scoped>.user-portrait{position:relative;overflow:hidden;}.user-portrait img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border-radius:inherit;}</style>
