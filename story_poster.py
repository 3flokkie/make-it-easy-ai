"""«Was dann?» long-form poster (18.12.2026). Cron: daily 15:00.
Takes the first ~/app/queue_story/*.mp4 (sorted by name) with its sidecar <stem>.json
{"title", "description", "tags"} and optional <stem>.jpg thumbnail, uploads to the story channel
(token_story.pickle) as a normal long-form video, moves the files to ~/app/posted/.
Separate from queue_poster.py on purpose: no #shorts, own tags, own category.
"""
import json, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from googleapiclient.http import MediaFileUpload
from uploader import get_authenticated_service, set_video_thumbnail

APP = Path('/home/azureuser/app')
Q, POSTED, TOKEN = APP / 'queue_story', APP / 'posted', 'token_story.pickle'


def main():
    Q.mkdir(parents=True, exist_ok=True); POSTED.mkdir(parents=True, exist_ok=True)
    vids = sorted(Q.glob('*.mp4'))
    if not vids:
        print('[story] queue empty'); return
    vid = vids[0]; meta_f = vid.with_suffix('.json')
    if not meta_f.exists():
        print('[story] ERROR: no sidecar json for', vid.name); return
    meta = json.loads(meta_f.read_text(encoding='utf-8'))
    body = {
        'snippet': {
            'title': meta['title'][:100],
            'description': meta['description'].replace('<', '').replace('>', '→')[:4900],
            'tags': meta.get('tags', []),
            'categoryId': meta.get('categoryId', '24'),
            'defaultLanguage': 'de', 'defaultAudioLanguage': 'de',
        },
        'status': {'privacyStatus': meta.get('privacy', 'public'), 'selfDeclaredMadeForKids': False},
    }
    yt = get_authenticated_service(token_name=TOKEN)
    req = yt.videos().insert(part='snippet,status', body=body, media_body=MediaFileUpload(str(vid), chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        st, resp = req.next_chunk()
        if st: print(f'[story] upload {int(st.progress() * 100)}%')
    vid_id = resp['id']; print('[story] POSTED: https://youtu.be/' + vid_id)
    thumb = vid.with_suffix('.jpg')
    if thumb.exists():
        set_video_thumbnail(vid_id, str(thumb), token_name=TOKEN)
    for f in (vid, meta_f, thumb):
        if f.exists(): shutil.move(str(f), str(POSTED / f'queue_story_{f.name}'))


if __name__ == '__main__':
    main()
