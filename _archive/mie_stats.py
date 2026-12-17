# Read-only channel stats. Runs ON THE SERVER: scp to /tmp/mie_stats.py, run with ~/app/.venv/bin/python, then remove.
import pickle, datetime
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
c = pickle.load(open('/home/azureuser/app/token.pickle','rb'))
if not c.valid: c.refresh(Request())
yt = build('youtube','v3',credentials=c); ya = build('youtubeAnalytics','v2',credentials=c)
ch = yt.channels().list(part='contentDetails,statistics',mine=True).execute()['items'][0]
print('subs', ch['statistics'].get('subscriberCount'), 'views', ch['statistics'].get('viewCount'))
up = ch['contentDetails']['relatedPlaylists']['uploads']
items = yt.playlistItems().list(part='contentDetails',playlistId=up,maxResults=6).execute()['items']
ids = [i['contentDetails']['videoId'] for i in items]
vs = yt.videos().list(part='snippet,statistics,status',id=','.join(ids)).execute()['items']
an = {}
try:
  r = ya.reports().query(ids='channel==MINE',startDate='2026-11-01',endDate=datetime.date.today().isoformat(),
     metrics='views,engagedViews,averageViewPercentage,averageViewDuration,likes,comments,subscribersGained',dimensions='video',filters='video=='+','.join(ids)).execute()
  for row in r.get('rows',[]): an[row[0]] = row[1:]
except Exception as e: print('an err', e)
for v in vs:
  s=v['statistics']; a=an.get(v['id'])
  print(v['snippet']['publishedAt'][:16], v['id'], v['status']['privacyStatus'], s.get('viewCount'), s.get('likeCount'), s.get('commentCount'), '|', a, '|', v['snippet']['title'][:60])
