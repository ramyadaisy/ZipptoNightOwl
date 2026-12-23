from streamlit.testing.v1 import AppTest
app=AppTest.from_file('app.py',default_timeout=25).run()
assert not app.exception
print([m.value for m in app.metric])
assert app.metric[0].value=='29,343'
assert app.metric[2].value=='₹-21.52'
app.selectbox[0].select('Hyderabad').run()
assert app.metric[2].value=='₹-52.14'
import datetime
app.date_input[0].set_value((datetime.date(2026,9,28),)*2).run()
print([m.value for m in app.metric])
assert not app.exception and app.metric[0].value=='108'
