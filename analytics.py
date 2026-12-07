from datetime import timedelta
from statistics import mean

def forecast(rows):
    rows=sorted(rows,key=lambda x:x[0]); dates=[x[0] for x in rows]
    if len(rows)<14 or len(set(dates))!=len(dates): return [],None
    def predict(history,day):
        same=[v for d,v in history if d.weekday()==day.weekday()]
        return mean(same[-4:] or [v for d,v in history[-14:]])
    errors=[abs(v-predict(rows[:i],d)) for i,(d,v) in enumerate(rows) if i>=max(14,len(rows)-14)]
    mae=mean(errors) if errors else None
    return [(dates[-1]+timedelta(days=i),predict(rows,dates[-1]+timedelta(days=i))) for i in range(1,8)],mae
