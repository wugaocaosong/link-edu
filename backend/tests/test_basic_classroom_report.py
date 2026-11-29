from services.classroom_reports import basic_report


def test_basic_report_uses_actual_quotes_and_never_invents_scores():
    events=[{'id':1,'type':'transcript','at_ms':68000,'data':{'text':'请说明像素是什么。'}}]
    report=basic_report(events,'图像数字化',{'eligible':True})
    assert report['generation_mode']=='basic-records'
    assert report['overall_score'] is None
    assert '1:08' in report['coaching_focuses'][0]['observation']
    assert '请说明像素是什么' in report['coaching_focuses'][0]['observation']
    assert report['coaching_focuses'][0]['evidence_ids']==[1]


def test_empty_basic_report_explicitly_marks_missing_material():
    report=basic_report([],'测试课堂',{'eligible':False})
    assert report['record_summary']['teacher_transcripts']==0
    assert report['coaching_focuses'][0]['evidence_status']=='insufficient'
    assert report['coaching_focuses'][0]['evidence_ids']==[]
