from pathlib import Path
import pandas as pd
import streamlit as st
import altair as alt

st.set_page_config(page_title='Zippto | Night Owl',page_icon='🌙',layout='wide')
base=Path(__file__).parent
data=pd.read_csv(base/'daily.csv',parse_dates=['date'])
ab=pd.read_csv(base/'experiment.csv',index_col=0)
st.markdown("""<style>
.block-container{padding-top:3.8rem;max-width:1400px}
[data-testid="stMetric"]{background:#172441;color:white;padding:14px 18px;border-radius:14px}
[data-testid="stMetricValue"],[data-testid="stMetricValue"] *{color:white!important}
[data-testid="stMetricLabel"] p{color:#bad0fa}
</style>""",unsafe_allow_html=True)
st.caption('ZIPPTO  /  OPERATIONS     •     28 SEP – 22 NOV 2026     •     IST')
st.title('Night Owl')
ops,test=st.tabs(['Delivery economics','Free delivery experiment'])
with ops:
    l,r=st.columns(2)
    city=l.selectbox('Market',['All cities']+sorted(data.city.unique()))
    lo,hi=data.date.min().date(),data.date.max().date()
    dates=r.date_input('Order dates',(lo,hi),min_value=lo,max_value=hi,format='DD/MM/YYYY')
    if len(dates)!=2:
        st.info('Choose an end date to complete the range.')
    else:
        df=data[data.date.dt.date.between(*dates)]
        if city!='All cities':
            df=df[df.city==city]
        def totals(frame,key):
            g=frame.groupby(key)[['orders','gmv','net','ontime','margin']].sum()
            g['per_order']=g.margin/g.orders
            return g.reset_index()
        g=totals(df,'period').set_index('period')
        n=g.loc['Night']
        d=g.loc['Day']
        cols=st.columns(4)
        for col,label,value in zip(cols,['Night orders','Night share','Night margin / order','Day margin / order'],
                                  [f'{n.orders:,.0f}',f'{n.orders/g.orders.sum():.2%}',f'₹{n.per_order:.2f}',f'₹{d.per_order:.2f}']):
            col.metric(label,value)
        night=df[df.period=='Night']
        cities=totals(night,'city').sort_values('per_order')
        worst=cities.iloc[0]
        st.write(f"**{worst.city}** {'has the lowest night margin' if city=='All cities' else 'night margin'} at **₹{worst.per_order:.2f} per order**. Night orders average ₹{n.gmv/n.orders:.2f} versus ₹{d.gmv/d.orders:.2f} by day.")
        a,b=st.columns([3,2])
        with a:
            st.subheader('Daily contribution per order')
            trend=totals(df,['date','period'])
            line=alt.Chart(trend).mark_line(point=True).encode(x=alt.X('date:T',title=None,axis=alt.Axis(format='%d %b')),y=alt.Y('per_order:Q',title='₹ / order',scale=alt.Scale(zero=True)),color=alt.Color('period:N',scale=alt.Scale(domain=['Day','Night'],range=['#058577','#7554d9']),legend=alt.Legend(title=None,orient='top')),tooltip=['date:T','period','orders',alt.Tooltip('per_order:Q',format='.2f')])
            st.altair_chart(line.properties(height=240),width='stretch')
        with b:
            st.subheader('Night margin by city')
            bar=alt.Chart(cities).mark_bar(size=28).encode(y=alt.Y('city:N',sort='x',title=None),x=alt.X('per_order:Q',title='₹ / order'),color=alt.condition('datum.per_order < 0',alt.value('#d65242'),alt.value('#058577')),tooltip=['city','orders',alt.Tooltip('per_order:Q',format='.2f')])
            st.altair_chart(bar.properties(height=240),width='stretch')
        st.subheader('Service and basket size')
        comparison=pd.DataFrame({'Orders':g.orders,'Net GMV':g.net.map('₹{:,.2f}'.format),'Average order':(g.gmv/g.orders).map('₹{:.2f}'.format),'On time':(g.ontime/g.orders).map('{:.2%}'.format),'Refunds / GMV':((g.gmv-g.net)/g.gmv).map('{:.2%}'.format),'Total contribution':g.margin.map('₹{:,.2f}'.format)})
        st.table(comparison)
        st.caption('Night covers midnight to before 4 AM IST. Contribution uses 22% of (GMV − discount) plus delivery fees, less rider, packaging and enabled night store costs. Refunds reduce net GMV and are reported separately from contribution.')
        st.download_button('Download selected daily data',df.to_csv(index=False),'zippto_selection.csv')
with test:
    st.subheader('Did free delivery increase night orders?')
    st.caption('Full launch period · All cities · Includes users with zero orders. Delivery filters do not apply here.')
    f,c=ab.loc['free_delivery'],ab.loc['control']
    diff=f['mean']-c['mean']
    error=1.96*(f['var']/f['size']+c['var']/c['size'])**.5
    for col,label,val in zip(st.columns(3),['Control orders / user','Free delivery orders / user','Relative lift'],[f"{c['mean']:.4f}",f"{f['mean']:.4f}",f"{diff/c['mean']:+.3%}"]):
        col.metric(label,val)
    st.write(f'Free delivery users placed **{diff*100:.2f} extra night orders per 100 assigned users**. The approximate 95% confidence interval is {(diff-error)*100:.2f} to {(diff+error)*100:.2f} extra orders per 100 users.')
    show=ab[['size','sum','buyers']].copy()
    show.columns=['Assigned users','Night orders','Night buyers']
    show['Buyer share']=(ab.buyers/ab['size']).map('{:.2%}'.format)
    show.index=['Control','Free delivery']
    st.table(show)
    st.info('The offer increased observed order frequency. Before expanding, compare contribution per assigned user across groups, including the delivery fees waived.')
    st.caption('The interval uses independent user counts and a large-sample normal approximation for the absolute difference in group means. Relative lift divides that difference by the control mean.')
