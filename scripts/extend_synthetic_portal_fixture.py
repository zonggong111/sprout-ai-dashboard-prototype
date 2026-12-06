"""Deterministic, non-confidential design extension for the bundled GA-shaped fixture."""
from pathlib import Path
import hashlib
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
EVENTS=ROOT/'outputs/tables/cleaned/cleaned_ga_events.csv'
SESSIONS=ROOT/'outputs/tables/cleaned/synthetic_ga4_sessions.csv'

def extend():
    events=pd.read_csv(EVENTS)
    if not events.event_name.eq('page_view').where(events.page_path.eq('/wellbeing-snapshot')).any():
        home=events.loc[events.page_title.eq('Parent Portal – Home')&events.event_name.eq('page_view')].sort_values('event_timestamp').drop_duplicates(['user_id_anonymised','session_id']).head(24)
        names=[('Wellbeing Snapshot','/wellbeing-snapshot'),('Lifestyle Questionnaire','/lifestyle-questionnaire'),('Health Plan','/health-plan'),('Learning Resources','/learning-resources')]
        added=[]
        for index,(_,source) in enumerate(home.iterrows()):
            row=source.copy();name,path=names[index//6]
            row.event_timestamp=(pd.Timestamp(source.event_timestamp)+pd.Timedelta(seconds=1)).isoformat(sep=' ')
            row.event_name='page_view';row.page_title=name;row.page_path=path;row.engagement_time=0
            row.is_first_login=False;row.chat_entry_event_flag=False;row.chat_message_event_flag=False
            row.feedback_event_flag=False;row.context_event_flag=False;row.quick_reply_entry_flag=False
            row.data_notice='SYNTHETIC DUMMY DATA - DESIGN COVERAGE EXTENSION; NOT REAL HPB OR PARENT DATA'
            added.append(row)
        events=pd.concat([events,pd.DataFrame(added)],ignore_index=True)
        events.to_csv(EVENTS,index=False)
    sessions=(events.sort_values('event_timestamp').drop_duplicates(['user_id_anonymised','session_id'])[['user_id_anonymised','session_id','event_timestamp']].rename(columns={'event_timestamp':'session_first_event_utc'}).reset_index(drop=True))
    sessions['session_first_event_utc']=pd.to_datetime(sessions.session_first_event_utc,utc=True)
    sessions=sessions.sort_values(['user_id_anonymised','session_first_event_utc','session_id']).reset_index(drop=True)
    sessions['is_returning_session']=sessions.groupby('user_id_anonymised').cumcount().gt(0)
    order=sorted(range(len(sessions)),key=lambda i:hashlib.sha256(str(sessions.loc[i,'session_id']).encode()).hexdigest())
    engaged=set(order[:round(len(sessions)*7/12)])
    sessions['is_engaged_session']=[i in engaged for i in range(len(sessions))]
    sessions['source_note']='SYNTHETIC session-level GA4 design flags; production engaged-session/returning definitions pending validation'
    sessions.to_csv(SESSIONS,index=False)
    print(f'{len(sessions)} sessions, {int(sessions.is_engaged_session.sum())} engaged, {int(sessions.is_returning_session.sum())} returning sessions; {len(events)} event rows')

if __name__=='__main__':extend()
