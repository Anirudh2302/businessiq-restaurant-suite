import hmac, json, os, uuid, re, math
from datetime import date, timedelta, datetime
from zoneinfo import ZoneInfo
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text
from analytics import forecast

st.set_page_config(page_title='BusinessIQ • Restaurant',page_icon='🍽️',layout='wide')
TODAY=datetime.now(ZoneInfo('Europe/London')).date()
SCHEMA={
 'Sales': [('day','Date','date'),('dish','Dish','text'),('quantity','Portions','int'),('price','Net price per portion (£)','money'),('cost','Food cost per portion (£)','money')],
 'Service days':[('day','Date','date'),('covers','Covers','int')],
 'Menu':[('name','Dish','text'),('category','Category','text'),('price','Net selling price (£)','money'),('cost','Food cost per portion (£)','money')],
 'Inventory':[('name','Ingredient','text'),('unit','Unit','text'),('quantity','On hand','num'),('threshold','Reorder threshold','num'),('cost','Unit cost (£)','money')],
 'Stock usage':[('day','Date','date'),('ingredient','Ingredient','text'),('quantity','Quantity','num'),('kind','Type',['Usage','Waste','Purchase'])],
 'Employees':[('name','Employee','text'),('role','Role','text'),('rate','Hourly wage (£)','money')],
 'Shifts':[('day','Date','date'),('employee','Employee','text'),('hours','Paid hours','num'),('rate','Hourly pay (£)','money'),('status','Status',['Completed','Planned'])],
 'Expenses':[('day','Date','date'),('category','Category','text'),('amount','Amount (£)','money'),('description','Description','text')],
 'Reservations':[('day','Date','date'),('time','Time (HH:MM)','time'),('guest','Guest reference','text'),('party','Party size','int'),('table','Table','text'),('status','Status',['Booked','Seated','Completed','Cancelled','No show'])],
 'Suppliers':[('name','Supplier','text'),('contact','Contact details','text')],
}

def secret(key):
    try:return str(st.secrets.get(key,os.getenv(key,'')))
    except FileNotFoundError:return os.getenv(key,'')

URL=secret('DATABASE_URL'); PASSWORD=secret('APP_PASSWORD'); LIVE=bool(URL and len(PASSWORD)>=16)
if bool(URL or PASSWORD) and not LIVE:
    st.error('Configuration incomplete. Set DATABASE_URL and APP_PASSWORD (16+ characters) together.');st.stop()

@st.cache_resource
def database(url):
    if not url.startswith(('postgresql://','postgresql+psycopg://','postgres://')):raise ValueError('PostgreSQL connection required')
    url=re.sub(r'^postgres(?:ql)?://','postgresql+psycopg://',url)
    engine=create_engine(url,pool_pre_ping=True,pool_size=2,max_overflow=2)
    with engine.begin() as c:c.execute(text('CREATE TABLE IF NOT EXISTS businessiq_records (id VARCHAR(36) PRIMARY KEY, module VARCHAR(40) NOT NULL, payload TEXT NOT NULL)'))
    return engine

if LIVE:
    if not st.session_state.get('authenticated'):
        st.title('BusinessIQ Restaurant');st.caption('Private restaurant workspace')
        with st.form('login'):
            pw=st.text_input('Access password',type='password'); submitted=st.form_submit_button('Sign in')
        if submitted:
            if hmac.compare_digest(pw.encode(),PASSWORD.encode()):st.session_state.authenticated=True;st.rerun()
            st.error('Incorrect password.')
        st.stop()
    try:db=database(URL)
    except Exception:st.error('Database connection failed. Check your Streamlit secrets and database access.');st.stop()
else:
    st.session_state.setdefault('records',{})

def rows(module):
    if not LIVE:return list(st.session_state.records.get(module,{}).values())
    with db.connect() as c:return [dict(json.loads(p),id=i) for i,p in c.execute(text('SELECT id,payload FROM businessiq_records WHERE module=:m ORDER BY id'),{'m':module})]

def store(module,record,rid=None):
    rid=rid or str(uuid.uuid4());record=dict(record,id=rid)
    if not LIVE:st.session_state.records.setdefault(module,{})[rid]=record;return
    with db.begin() as c:c.execute(text('INSERT INTO businessiq_records(id,module,payload) VALUES(:id,:m,:p) ON CONFLICT(id) DO UPDATE SET payload=EXCLUDED.payload WHERE businessiq_records.module=EXCLUDED.module'),{'id':rid,'m':module,'p':json.dumps(record)})

def remove(module,rid):
    if not LIVE:st.session_state.records.get(module,{}).pop(rid,None);return
    with db.begin() as c:c.execute(text('DELETE FROM businessiq_records WHERE module=:m AND id=:id'),{'m':module,'id':rid})

def sample():
    dishes=[('Margherita','Pizza',12.5,3.1),('Sea bass','Main',22.5,8.7),('Chocolate tart','Dessert',7.5,1.8)]
    for name,cat,p,c in dishes:store('Menu',dict(name=name,category=cat,price=p,cost=c))
    for i in range(42):
        d=TODAY-timedelta(days=42-i); weekend=d.weekday()>=4; day=d.isoformat(); covers=0
        for j,(name,cat,p,c) in enumerate(dishes):
            q=20+j*4+i%6+int(weekend)*12;covers+=q
            store('Sales',dict(day=day,dish=name,quantity=q,price=p,cost=c))
        store('Service days',dict(day=day,covers=round(covers*.8)))
        store('Shifts',dict(day=day,employee='Demo team',hours=18+int(weekend)*8,rate=13.5,status='Completed'))
    for n,u,q,t,c in [('Tomatoes','kg',4,8,2.4),('Flour','kg',25,10,1.3),('Olive oil','L',3,5,9.2)]:store('Inventory',dict(name=n,unit=u,quantity=q,threshold=t,cost=c))
    store('Expenses',dict(day=(TODAY-timedelta(days=7)).isoformat(),category='Rent',amount=1200,description='Sample rent'))

def gbp(x):return f'£{x:,.2f}'
def total_sales(s):return sum(round(x['quantity']*x['price'],2) for x in s)
def food_cost(s):return sum(round(x['quantity']*x['cost'],2) for x in s)
def costs(shifts):return sum(round(x['hours']*x['rate'],2) for x in shifts if x['status']=='Completed')
def pct(a,b):return f'{a/b:.1%}' if b else '—'
def csv_export(module,records):
    df=pd.DataFrame(records,columns=[k for k,_,_ in SCHEMA[module]])
    for c in df.select_dtypes(include='object').columns:df[c]=df[c].map(lambda v:"'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v)
    return df.to_csv(index=False).encode('utf-8')

def field(k,label,kind,old,key):
    v=old.get(k)
    if kind=='date':return st.date_input(label,value=date.fromisoformat(v) if v else TODAY,key=key).isoformat()
    if isinstance(kind,list):return st.selectbox(label,kind,index=kind.index(v) if v in kind else 0,key=key)
    if kind in ('text','time'):return st.text_input(label,value=str(v or ''),max_chars=150,key=key).strip()
    if kind=='int':return st.number_input(label,min_value=0,max_value=10000000,value=int(v or 0),step=1,key=key)
    return st.number_input(label,min_value=0.0,max_value=10000000.0,value=float(v or 0),step=0.01,format='%.2f' if kind=='money' else '%.3f',key=key)

def validate(module,record):
    for k,label,kind in SCHEMA[module]:
        if kind=='text' and not 1<=len(record[k])<=150:raise ValueError(label+' is required.')
        if kind=='time':datetime.strptime(record[k],'%H:%M')
        if kind in ('money','int','num') and (not math.isfinite(record[k]) or record[k]<0):raise ValueError('Invalid numeric value.')
    if module=='Sales' and record['quantity']<1:raise ValueError('Enter at least one portion.')
    if module=='Reservations' and record['party']<1:raise ValueError('Party size must be positive.')
    if module=='Shifts' and not 0<record['hours']<=24:raise ValueError('Paid hours must be between 0 and 24.')
    if module=='Service days' and any(x['day']==record['day'] and x['id']!=record.get('id') for x in rows(module)):raise ValueError('Only one service record per date.')

st.sidebar.title('BusinessIQ');st.sidebar.caption('RESTAURANT EDITION')
page=st.sidebar.radio('Workspace',['Dashboard','Forecasts','Menu analysis','Scenario planner','Reports']+list(SCHEMA))
if LIVE:
    if st.sidebar.button('Sign out'):st.session_state.authenticated=False;st.rerun()
    st.sidebar.success('Private database mode')
else:
    st.sidebar.warning('Demo mode • records are temporary. Do not enter real personal data.')
    if not any(rows(m) for m in SCHEMA) and st.sidebar.button('Load sample restaurant'):sample();st.rerun()
    if st.sidebar.button('Clear demo records'):st.session_state.records={};st.rerun()

if page in SCHEMA:
    st.title(page);records=rows(page)
    if page=='Inventory':st.caption('On-hand quantities are maintained manually; stock usage is a separate analytical log, not an automatic stock deduction.')
    if page=='Sales':st.caption('Enter actual net prices and costs per portion, excluding VAT. One line per dish or sale batch.')
    if page=='Expenses':st.caption('Exclude food costs and wages already recorded elsewhere.')
    if records:st.dataframe(pd.DataFrame(records).drop(columns='id'),hide_index=True,use_container_width=True)
    else:st.info('No records yet. Add your first record below.')
    ids={r['id']:r for r in records};rid=st.selectbox('Add or edit record',[None]+list(ids),format_func=lambda x:'New record' if x is None else ' · '.join(str(v) for k,v in ids[x].items() if k!='id')[:120])
    with st.form('record'+page+str(rid)):
        record={k:field(k,l,t,ids.get(rid,{}),page+str(rid)+k) for k,l,t in SCHEMA[page]}
        submitted=st.form_submit_button('Save record',type='primary')
    if submitted:
        try:
            if rid:record['id']=rid
            validate(page,record);store(page,record,rid);st.rerun()
        except ValueError as e:st.error(str(e))
        except Exception:st.error('Record could not be saved.')
    if rid and st.checkbox('Confirm deletion of selected record') and st.button('Delete record'):remove(page,rid);st.rerun()
    st.download_button('Export CSV',csv_export(page,records),page.lower().replace(' ','-')+'.csv','text/csv')
    st.stop()

sales=rows('Sales');shifts=rows('Shifts');expenses=rows('Expenses');service=rows('Service days');inventory=rows('Inventory')
st.title(page)
if page in ('Dashboard','Menu analysis','Reports','Scenario planner'):
    c1,c2=st.columns(2);start=c1.date_input('From',TODAY-timedelta(days=29));end=c2.date_input('To',TODAY)
    if start>end:st.error('Start must precede end.');st.stop()
    def period(rs):return [x for x in rs if start.isoformat()<=x['day']<=end.isoformat()]
    sales=period(sales);shifts=period(shifts);expenses=period(expenses);service=period(service)
    revenue=total_sales(sales);food=food_cost(sales);labour=costs(shifts);other=sum(x['amount'] for x in expenses);profit=revenue-food-labour-other;covers=sum(x['covers'] for x in service)
    def daily(rs):
        d={}
        for r in rs:d[r['day']]=d.get(r['day'],0)+r['price']*r['quantity']
        return d
    if page=='Dashboard':
        for labels in [[('Net sales',gbp(revenue)),('Operating contribution',gbp(profit)),('Food cost %',pct(food,revenue)),('Labour %',pct(labour,revenue))],[('Covers',str(covers)),('Spend per cover',gbp(revenue/covers) if covers else '—'),('Prime cost %',pct(food+labour,revenue)),('Operating expenses',gbp(other))]]:
            for col,(label,value) in zip(st.columns(4),labels):col.metric(label,value)
        st.caption('Operating contribution = recorded net sales − food costs − completed wages − other expenses. Not statutory net profit; completeness and timing of records matter.')
        if sales:st.line_chart(pd.Series(daily(sales),name='Net sales (£)').sort_index())
        st.subheader('Business insights')
        if not sales:st.info('Enter sales to calculate meaningful trends.')
        if revenue and food/revenue>.35:st.warning('Food cost exceeds illustrative 35% target. Review recipe costs and waste.')
        if revenue and labour/revenue>.35:st.warning('Recorded labour exceeds illustrative 35% target. Review staffing against demand.')
        if profit<0:st.warning('Negative recorded contribution. Check sales and cost completeness.')
        low=[x for x in inventory if x['quantity']<=x['threshold']]
        if low:st.warning('At or below reorder point: '+', '.join(x['name'] for x in low))
        st.caption('Rule-based insights, not generative AI.')
    elif page=='Menu analysis':
        data={}
        for x in sales:
            v=data.setdefault(x['dish'],[0,0,0]);v[0]+=x['quantity'];v[1]+=x['quantity']*x['price'];v[2]+=x['quantity']*x['cost']
        if data:
            df=pd.DataFrame([{'Dish':k,'Portions':v[0],'Revenue':v[1],'Contribution':v[1]-v[2],'Margin per portion':(v[1]-v[2])/v[0]} for k,v in data.items()]);pop=df.Portions.sum()/len(df)*.7;avg=df.Contribution.sum()/df.Portions.sum();df['Class']=[('Star' if p>=pop else 'Puzzle') if m>=avg else ('Plowhorse' if p>=pop else 'Dog') for p,m in zip(df.Portions,df['Margin per portion'])];st.dataframe(df,hide_index=True);st.bar_chart(df.set_index('Dish')['Contribution']);st.caption('Classification uses 70% of average popularity and weighted average margin per portion.')
        else:st.info('No dish sales in this period.')
    elif page=='Scenario planner':
        st.caption('Illustrative scenario, not a demand model. Price and volume changes are independent assumptions; labour and overheads are held fixed unless adjusted.')
        p=st.slider('Price change %',-30,50,0)/100;v=st.slider('Volume change %',-50,50,0)/100;f=st.slider('Food unit cost change %',-30,50,0)/100;l=st.slider('Labour cost change %',-30,50,0)/100
        result=revenue*(1+p)*(1+v)-food*(1+v)*(1+f)-labour*(1+l)-other
        st.metric('Scenario operating contribution',gbp(result),gbp(result-profit));st.metric('Baseline',gbp(profit))
    else:
        summary=pd.DataFrame({'Metric':['Net sales','Food cost','Completed wages','Operating expenses','Operating contribution','Covers'],'Value':[revenue,food,labour,other,profit,covers]});st.dataframe(summary,hide_index=True);st.download_button('Export management report',summary.to_csv(index=False),'management-report.csv','text/csv')
else:
    st.caption('Seven-day baseline using up to four matching weekdays, or the latest 14 observations. Requires at least 14 recorded days. Missing dates are not interpreted as zero.')
    values={date.fromisoformat(x['day']):0.0 for x in service}
    for x in sales:
        d=date.fromisoformat(x['day']);values[d]=values.get(d,0)+x['price']*x['quantity']
    history=sorted(values.items());future,mae=forecast(history)
    if future:
        st.metric('Next seven days forecast',gbp(sum(v for _,v in future)));st.metric('Backtest MAE',gbp(mae) if mae is not None else 'Not enough holdout data')
        df=pd.DataFrame(history+future,columns=['Date','Sales']);df['Actual']=[v if i<len(history) else None for i,v in enumerate(df.Sales)];df['Forecast']=[v if i>=len(history)-1 else None for i,v in enumerate(df.Sales)];st.line_chart(df.set_index('Date')[['Actual','Forecast']]);st.dataframe(pd.DataFrame(future,columns=['Date','Forecast (£)']),hide_index=True)
    else:st.info('Add at least 14 distinct service or sales days.')
    st.subheader('Ingredient usage forecast');usage=rows('Stock usage');ingredients=sorted(set(x['ingredient'] for x in usage if x['kind']=='Usage'))
    if ingredients:
        ingredient=st.selectbox('Ingredient',ingredients);d={}
        for x in usage:
            if x['ingredient']==ingredient and x['kind']=='Usage':day=date.fromisoformat(x['day']);d[day]=d.get(day,0)+x['quantity']
        fut,err=forecast(sorted(d.items()))
        if fut:st.dataframe(pd.DataFrame(fut,columns=['Date','Predicted usage']),hide_index=True);st.caption('Use consistent units; missing usage days are not interpreted as zero.')
        else:st.info('Need at least 14 recorded usage dates for this ingredient.')
    else:st.info('Record ingredient usage to enable demand forecasting.')
