from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title='E-Commerce Sales Analytics', page_icon='🛒', layout='wide')

@st.cache_data
def load_data():
    raw = pd.read_csv(Path(__file__).parent / 'data.csv.gz', dtype={'InvoiceNo': str, 'StockCode': str})
    df = raw.drop_duplicates().copy()
    df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'], format='%m/%d/%Y %H:%M', errors='coerce')
    df = df.loc[df.InvoiceDate.notna() & (df.Quantity > 0) & (df.UnitPrice > 0)].copy()
    df['Description'] = df['Description'].fillna('Unknown product')
    df['Revenue'] = df.Quantity * df.UnitPrice
    return df, len(raw), int(raw.duplicated().sum())

df, original, duplicates = load_data()
st.title('🛒 E-Commerce Sales Analytics Dashboard')
st.caption('UK-based online retailer | December 2010–December 2011 | Currency: GBP (£)')
st.sidebar.header('Filter transactions')
countries = st.sidebar.multiselect('Country (empty = all)', sorted(df.Country.unique()))
dates = st.sidebar.date_input('Invoice date range', value=(df.InvoiceDate.min().date(), df.InvoiceDate.max().date()), min_value=df.InvoiceDate.min().date(), max_value=df.InvoiceDate.max().date())
products = st.sidebar.multiselect('Product (empty = all)', sorted(df.Description.unique()))
f = df
if countries: f = f[f.Country.isin(countries)]
if products: f = f[f.Description.isin(products)]
if isinstance(dates, (tuple,list)) and len(dates)==2:
    f = f[(f.InvoiceDate >= pd.Timestamp(dates[0])) & (f.InvoiceDate < pd.Timestamp(dates[1])+pd.Timedelta(days=1))]
else:
    st.info('Select both start and end dates to apply the date filter.')
if f.empty:
    st.warning('No transactions match the filters. Choose another range or clear a filter.')
    st.stop()
cols = st.columns(4)
for c,(label,value) in zip(cols,[('Sales revenue',f"£{f.Revenue.sum():,.2f}"),('Orders',f'{f.InvoiceNo.nunique():,}'),('Items sold',f'{f.Quantity.sum():,}'),('Identified customers',f'{f.CustomerID.nunique():,}')]):
    c.metric(label,value)
st.caption(f'{len(f):,} transaction lines match the current filters. Revenue excludes returns and zero-price transactions; it is not net revenue or profit.')
st.subheader('Guiding questions')
st.markdown('1. Which countries generate the most sales revenue?\n2. How does revenue change across months?\n3. How are sales distributed between countries?\n4. How are quantity, unit price and revenue related?')
country = f.groupby('Country',as_index=False).Revenue.sum().sort_values('Revenue',ascending=False)
monthly = f.groupby(f.InvoiceDate.dt.to_period('M').dt.to_timestamp()).Revenue.sum().reset_index()
a,b=st.columns(2)
with a:
    st.plotly_chart(px.bar(country.head(10),x='Country',y='Revenue',title='Top 10 countries by revenue',labels={'Revenue':'Sales revenue (£)'}),use_container_width=True)
with b:
    st.plotly_chart(px.line(monthly,x='InvoiceDate',y='Revenue',markers=True,title='Monthly sales revenue',labels={'InvoiceDate':'Month','Revenue':'Sales revenue (£)'}),use_container_width=True)
a,b=st.columns(2)
with a:
    shares=country.copy(); shares.loc[~shares.index.isin(country.head(5).index),'Country']='Other countries'; shares=shares.groupby('Country',as_index=False).Revenue.sum()
    st.plotly_chart(px.pie(shares,names='Country',values='Revenue',hole=.45,title='Revenue share: top 5 countries and others'),use_container_width=True)
with b:
    sample=f.sample(n=min(10000,len(f)),random_state=42)
    st.plotly_chart(px.scatter(sample,x='Quantity',y='UnitPrice',hover_data=['Country','Revenue'],opacity=.45,render_mode='webgl',title='Quantity versus unit price',labels={'UnitPrice':'Unit price (£)','Quantity':'Items per transaction line'}),use_container_width=True)
    st.caption(f'Scatter plot displays a reproducible sample of {len(sample):,} filtered records for performance.')
st.subheader('Correlation heatmap')
corr=f[['Quantity','UnitPrice','Revenue']].corr()
st.plotly_chart(px.imshow(corr,text_auto='.2f',zmin=-1,zmax=1,color_continuous_scale='RdBu_r',aspect='auto',title='Pearson correlation of numerical variables'),use_container_width=True)
st.caption('Revenue = Quantity × UnitPrice. Correlations involving revenue partly reflect this mathematical relationship. Undefined correlations may appear blank when a variable has no variation.')
with st.expander('Data preparation and source'):
    st.write(f'Original rows: {original:,}; exact duplicates removed: {duplicates:,}; invalid dates or nonpositive quantity/price excluded after deduplication: {original-duplicates-len(df):,}; retained rows: {len(df):,}.')
    st.write('Dates converted to datetime; missing descriptions labeled Unknown product; missing customer IDs retained for revenue but excluded from unique customer counts. Invoice and customer identifiers are not used as numerical measurements.')
    st.markdown('Source: [Kaggle E-Commerce Data](https://www.kaggle.com/datasets/carrie1/ecommerce-data) | [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)')
st.subheader('Transaction preview')
st.dataframe(f.head(1000),use_container_width=True,hide_index=True)
st.caption('Showing up to 1,000 filtered records.')
