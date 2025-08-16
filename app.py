import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import numpy as np
import re
from io import StringIO

st.set_page_config(
    page_title="Personal Finance Tracker",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

CATEGORIES = {
    'Food & Dining': ['restaurant', 'cafe', 'coffee', 'food', 'pizza', 'burger', 'sushi', 'lunch', 'dinner', 'breakfast', 'mcdonald', 'starbucks', 'uber eats', 'doordash', 'grubhub'],
    'Transportation': ['uber', 'lyft', 'gas', 'fuel', 'parking', 'transit', 'metro', 'bus', 'taxi', 'car', 'auto', 'shell', 'chevron', 'exxon'],
    'Shopping': ['amazon', 'walmart', 'target', 'store', 'shop', 'mall', 'retail', 'clothing', 'shoes', 'fashion', 'ebay', 'etsy'],
    'Entertainment': ['netflix', 'spotify', 'movie', 'cinema', 'game', 'concert', 'theater', 'music', 'hulu', 'disney', 'hbo', 'steam', 'playstation', 'xbox'],
    'Utilities': ['electric', 'water', 'gas', 'internet', 'phone', 'utility', 'verizon', 'at&t', 'comcast', 'power', 'energy'],
    'Healthcare': ['pharmacy', 'doctor', 'hospital', 'medical', 'health', 'cvs', 'walgreens', 'dental', 'clinic', 'medicine'],
    'Groceries': ['grocery', 'supermarket', 'whole foods', 'trader joe', 'kroger', 'safeway', 'publix', 'aldi', 'costco'],
    'Rent & Housing': ['rent', 'mortgage', 'lease', 'apartment', 'housing', 'property'],
    'Insurance': ['insurance', 'geico', 'allstate', 'progressive', 'state farm'],
    'Education': ['tuition', 'school', 'university', 'college', 'course', 'udemy', 'coursera', 'education'],
    'Fitness': ['gym', 'fitness', 'yoga', 'pilates', 'crossfit', 'workout', 'sport'],
    'Travel': ['hotel', 'flight', 'airbnb', 'airline', 'booking', 'expedia', 'travel', 'vacation'],
    'Subscriptions': ['subscription', 'membership', 'annual', 'monthly'],
    'Other': []
}

def categorize_transaction(description, amount=None):
    """Categorize a transaction based on its description"""
    if pd.isna(description):
        return 'Other'
    
    description_lower = str(description).lower()
    
    if amount and amount > 0:
        return 'Income'
    
    for category, keywords in CATEGORIES.items():
        for keyword in keywords:
            if keyword in description_lower:
                return category
    
    return 'Other'

def generate_sample_data():
    """Generate sample transaction data"""
    np.random.seed(42)
    
    sample_merchants = {
        'Food & Dining': ['Starbucks Coffee', 'McDonalds', 'Chipotle Mexican Grill', 'Pizza Hut', 'Subway'],
        'Transportation': ['Uber Trip', 'Shell Gas Station', 'Chevron', 'Metro Transit', 'Parking Meter'],
        'Shopping': ['Amazon.com', 'Target Store', 'Walmart', 'Best Buy', 'Home Depot'],
        'Entertainment': ['Netflix Subscription', 'Spotify', 'AMC Theaters', 'Steam Games', 'Concert Tickets'],
        'Groceries': ['Whole Foods Market', 'Trader Joes', 'Kroger', 'Safeway', 'Costco Wholesale'],
        'Utilities': ['Electric Company', 'Water Utility', 'Internet Service', 'Mobile Phone', 'Gas Company'],
        'Income': ['Salary Deposit', 'Freelance Payment', 'Refund', 'Investment Return', 'Bonus']
    }
    
    transactions = []
    start_date = datetime.now() - timedelta(days=180)
    
    for i in range(200):
        category = np.random.choice(list(sample_merchants.keys()), p=[0.25, 0.15, 0.20, 0.10, 0.15, 0.10, 0.05])
        merchant = np.random.choice(sample_merchants[category])
        
        if category == 'Income':
            amount = np.random.uniform(1000, 5000)
        elif category == 'Rent & Housing':
            amount = -np.random.uniform(1000, 3000)
        elif category == 'Utilities':
            amount = -np.random.uniform(50, 200)
        else:
            amount = -np.random.uniform(10, 500)
        
        date = start_date + timedelta(days=np.random.randint(0, 180))
        
        transactions.append({
            'Date': date,
            'Description': merchant,
            'Amount': round(amount, 2)
        })
    
    return pd.DataFrame(transactions).sort_values('Date', ascending=False)

def process_uploaded_file(uploaded_file):
    """Process uploaded CSV file and return DataFrame"""
    try:
        df = pd.read_csv(uploaded_file)
        
        if 'TransactionAmount' in df.columns and 'TransactionDate' in df.columns:
            df = df.rename(columns={
                'TransactionAmount': 'Amount',
                'TransactionDate': 'Date'
            })
            if 'MerchantID' in df.columns:
                df['Description'] = df['MerchantID'].astype(str) + ' - ' + df.get('Channel', '')
            else:
                df['Description'] = df.get('TransactionType', 'Transaction')
            
            if 'TransactionType' in df.columns:
                df['Amount'] = df.apply(lambda row: -abs(row['Amount']) if row['TransactionType'] == 'Debit' else abs(row['Amount']), axis=1)
        
        elif not all(col in df.columns for col in ['Date', 'Description', 'Amount']):
            date_col = next((col for col in df.columns if 'date' in col.lower()), None)
            desc_col = next((col for col in df.columns if any(word in col.lower() for word in ['description', 'merchant', 'payee'])), None)
            amount_col = next((col for col in df.columns if 'amount' in col.lower()), None)
            
            if date_col and desc_col and amount_col:
                df = df.rename(columns={
                    date_col: 'Date',
                    desc_col: 'Description',
                    amount_col: 'Amount'
                })
        
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        df['Amount'] = pd.to_numeric(df['Amount'], errors='coerce')
        
        df = df.dropna(subset=['Date', 'Amount'])
        
        return df
    except Exception as e:
        st.error(f"Error processing file: {str(e)}")
        return None

def main():
    st.title("💰 Personal Finance Tracker")
    st.markdown("Track expenses, visualize spending patterns, and get budget insights")
    
    with st.sidebar:
        st.header("📁 Data Input")
        
        data_source = st.radio(
            "Choose data source:",
            ["Upload CSV", "Use Sample Data", "Load Test Data"]
        )
        
        df = None
        
        if data_source == "Upload CSV":
            uploaded_file = st.file_uploader(
                "Upload bank statement (CSV)",
                type=['csv'],
                help="File should contain Date, Description, and Amount columns"
            )
            
            if uploaded_file:
                df = process_uploaded_file(uploaded_file)
        
        elif data_source == "Use Sample Data":
            df = generate_sample_data()
            st.success("Sample data loaded successfully!")
        
        else:
            try:
                df = pd.read_csv('transactions_test_data.csv')
                df = process_uploaded_file(StringIO(df.to_csv(index=False)))
                st.success("Test data loaded successfully!")
            except:
                st.info("Test data file not found. Using sample data instead.")
                df = generate_sample_data()
    
    if df is not None and not df.empty:
        df['Category'] = df.apply(lambda row: categorize_transaction(row['Description'], row['Amount']), axis=1)
        
        df['Month'] = df['Date'].dt.to_period('M').astype(str)
        df['Year'] = df['Date'].dt.year
        
        with st.sidebar:
            st.markdown("---")
            st.header("🔍 Filters")
            
            date_range = st.date_input(
                "Date Range",
                value=(df['Date'].min(), df['Date'].max()),
                min_value=df['Date'].min(),
                max_value=df['Date'].max()
            )
            
            selected_categories = st.multiselect(
                "Categories",
                options=df['Category'].unique(),
                default=df['Category'].unique()
            )
            
            search_term = st.text_input("Search transactions", placeholder="Enter keyword...")
        
        mask = (df['Date'].dt.date >= date_range[0]) & (df['Date'].dt.date <= date_range[1])
        mask &= df['Category'].isin(selected_categories)
        
        if search_term:
            mask &= df['Description'].str.contains(search_term, case=False, na=False)
        
        filtered_df = df[mask].copy()
        
        col1, col2, col3, col4 = st.columns(4)
        
        total_income = filtered_df[filtered_df['Amount'] > 0]['Amount'].sum()
        total_expenses = abs(filtered_df[filtered_df['Amount'] < 0]['Amount'].sum())
        net_savings = total_income - total_expenses
        num_transactions = len(filtered_df)
        
        with col1:
            st.metric("💵 Total Income", f"${total_income:,.2f}")
        with col2:
            st.metric("💸 Total Expenses", f"${total_expenses:,.2f}")
        with col3:
            delta_color = "normal" if net_savings >= 0 else "inverse"
            st.metric("💰 Net Savings", f"${net_savings:,.2f}", delta_color=delta_color)
        with col4:
            st.metric("📊 Transactions", f"{num_transactions:,}")
        
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Overview", "📈 Trends", "🔍 Transactions", "💡 Insights", "✏️ Categorization"])
        
        with tab1:
            col1, col2 = st.columns(2)
            
            with col1:
                expense_df = filtered_df[filtered_df['Amount'] < 0].copy()
                expense_df['Amount'] = abs(expense_df['Amount'])
                category_summary = expense_df.groupby('Category')['Amount'].sum().sort_values(ascending=False)
                
                if not category_summary.empty:
                    fig_pie = px.pie(
                        values=category_summary.values,
                        names=category_summary.index,
                        title="Spending by Category",
                        hole=0.4
                    )
                    fig_pie.update_traces(textposition='inside', textinfo='percent+label')
                    st.plotly_chart(fig_pie, use_container_width=True)
            
            with col2:
                top_expenses = expense_df.nlargest(10, 'Amount')[['Date', 'Description', 'Amount', 'Category']]
                fig_bar = px.bar(
                    top_expenses,
                    x='Amount',
                    y='Description',
                    orientation='h',
                    title="Top 10 Expenses",
                    color='Category'
                )
                fig_bar.update_layout(showlegend=False, height=400)
                st.plotly_chart(fig_bar, use_container_width=True)
        
        with tab2:
            monthly_data = filtered_df.groupby(['Month', 'Category'])['Amount'].sum().reset_index()
            monthly_data['Amount'] = abs(monthly_data['Amount'])
            
            fig_trend = px.line(
                monthly_data[monthly_data['Amount'] > 0],
                x='Month',
                y='Amount',
                color='Category',
                title="Monthly Spending Trends by Category",
                markers=True
            )
            fig_trend.update_layout(height=500)
            st.plotly_chart(fig_trend, use_container_width=True)
            
            daily_spending = filtered_df[filtered_df['Amount'] < 0].copy()
            daily_spending['Amount'] = abs(daily_spending['Amount'])
            daily_summary = daily_spending.groupby('Date')['Amount'].sum().reset_index()
            
            fig_daily = px.scatter(
                daily_summary,
                x='Date',
                y='Amount',
                title="Daily Spending Pattern"
            )
            fig_daily.update_layout(height=400)
            st.plotly_chart(fig_daily, use_container_width=True)
        
        with tab3:
            st.subheader("Transaction Details")
            
            display_df = filtered_df[['Date', 'Description', 'Amount', 'Category']].copy()
            display_df['Date'] = display_df['Date'].dt.strftime('%Y-%m-%d')
            display_df['Amount'] = display_df['Amount'].apply(lambda x: f"${x:,.2f}")
            
            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Date": st.column_config.TextColumn("Date", width="small"),
                    "Description": st.column_config.TextColumn("Description", width="large"),
                    "Amount": st.column_config.TextColumn("Amount", width="small"),
                    "Category": st.column_config.TextColumn("Category", width="medium")
                }
            )
            
            csv = filtered_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Filtered Transactions",
                data=csv,
                file_name=f"transactions_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
        
        with tab4:
            st.subheader("💡 Budget Insights & Recommendations")
            
            expense_df = filtered_df[filtered_df['Amount'] < 0].copy()
            expense_df['Amount'] = abs(expense_df['Amount'])
            
            if not expense_df.empty:
                avg_monthly_spending = expense_df.groupby('Month')['Amount'].sum().mean()
                highest_category = expense_df.groupby('Category')['Amount'].sum().idxmax()
                highest_category_amount = expense_df.groupby('Category')['Amount'].sum().max()
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.info(f"**Average Monthly Spending:** ${avg_monthly_spending:,.2f}")
                    st.warning(f"**Highest Spending Category:** {highest_category} (${highest_category_amount:,.2f})")
                
                with col2:
                    if net_savings < 0:
                        st.error(f"⚠️ You're spending ${abs(net_savings):,.2f} more than you earn!")
                    else:
                        savings_rate = (net_savings / total_income * 100) if total_income > 0 else 0
                        st.success(f"✅ Savings Rate: {savings_rate:.1f}%")
                
                st.markdown("### 📌 Recommendations")
                
                recommendations = []
                
                if highest_category == 'Food & Dining' and highest_category_amount > avg_monthly_spending * 0.3:
                    recommendations.append("🍽️ Consider meal prepping to reduce dining out expenses")
                
                if 'Entertainment' in expense_df['Category'].values:
                    entertainment_spending = expense_df[expense_df['Category'] == 'Entertainment']['Amount'].sum()
                    if entertainment_spending > avg_monthly_spending * 0.15:
                        recommendations.append("🎬 Review entertainment subscriptions and cancel unused services")
                
                if 'Transportation' in expense_df['Category'].values:
                    transport_spending = expense_df[expense_df['Category'] == 'Transportation']['Amount'].sum()
                    if transport_spending > avg_monthly_spending * 0.2:
                        recommendations.append("🚗 Consider carpooling or public transportation to reduce costs")
                
                if net_savings < total_income * 0.2:
                    recommendations.append("💰 Aim to save at least 20% of your income for financial security")
                
                if 'Shopping' in expense_df['Category'].values:
                    shopping_spending = expense_df[expense_df['Category'] == 'Shopping']['Amount'].sum()
                    if shopping_spending > avg_monthly_spending * 0.25:
                        recommendations.append("🛍️ Create a shopping list and stick to it to avoid impulse purchases")
                
                if len(recommendations) == 0:
                    recommendations.append("✨ Great job managing your finances! Keep tracking your expenses")
                
                for rec in recommendations:
                    st.write(f"• {rec}")
                
                st.markdown("### 📊 Suggested Monthly Budget")
                
                suggested_budget = {
                    'Housing & Utilities': 0.30,
                    'Food & Groceries': 0.15,
                    'Transportation': 0.15,
                    'Insurance': 0.10,
                    'Savings': 0.20,
                    'Entertainment & Other': 0.10
                }
                
                if total_income > 0:
                    budget_df = pd.DataFrame([
                        {'Category': cat, 'Suggested Amount': f"${total_income * pct / 12:,.2f}", 'Percentage': f"{pct*100:.0f}%"}
                        for cat, pct in suggested_budget.items()
                    ])
                    
                    st.dataframe(budget_df, hide_index=True, use_container_width=True)
        
        with tab5:
            st.subheader("✏️ Manual Category Override")
            st.info("You can manually update transaction categories here")
            
            transaction_to_edit = st.selectbox(
                "Select transaction to recategorize",
                options=filtered_df.index,
                format_func=lambda x: f"{filtered_df.loc[x, 'Date'].strftime('%Y-%m-%d')} - {filtered_df.loc[x, 'Description']} - ${filtered_df.loc[x, 'Amount']:,.2f}"
            )
            
            if transaction_to_edit is not None:
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Current Category:** {filtered_df.loc[transaction_to_edit, 'Category']}")
                with col2:
                    new_category = st.selectbox(
                        "New Category",
                        options=list(CATEGORIES.keys()) + ['Income'],
                        index=list(CATEGORIES.keys()).index(filtered_df.loc[transaction_to_edit, 'Category']) if filtered_df.loc[transaction_to_edit, 'Category'] in CATEGORIES else 0
                    )
                
                if st.button("Update Category"):
                    df.loc[transaction_to_edit, 'Category'] = new_category
                    st.success(f"Category updated to {new_category}")
                    st.rerun()
    
    else:
        st.info("👆 Please upload a CSV file or use sample data to get started")
        
        col1, col2 = st.columns(2)
        
        with col1:
            with st.expander("ℹ️ Expected CSV Format"):
                st.markdown("""
                Your CSV file should contain at least these columns:
                - **Date**: Transaction date (YYYY-MM-DD format)
                - **Description**: Merchant or transaction description
                - **Amount**: Transaction amount (negative for expenses, positive for income)
                
                Example:
                ```
                Date,Description,Amount
                2024-01-15,Starbucks Coffee,-5.75
                2024-01-15,Salary Deposit,3500.00
                2024-01-16,Grocery Store,-125.50
                ```
                """)
        
        with col2:
            with st.expander("📥 Download Sample Credit Card Statement"):
                st.markdown("""
                **Try the app with realistic sample data!**
                
                Download this sample credit card statement file containing:
                - 4 months of transactions (Aug-Dec 2024)
                - Real merchant names (Costco, Trader Joe's, United Airlines, etc.)
                - Various spending categories
                - Income transactions (salary, cash back)
                - Realistic amounts and patterns
                
                After downloading, upload it using the sidebar to see the app in action!
                """)
                
                try:
                    with open('credit_card_statement.csv', 'r') as f:
                        sample_csv = f.read()
                    
                    st.download_button(
                        label="⬇️ Download Sample Credit Card Statement",
                        data=sample_csv,
                        file_name="sample_credit_card_statement.csv",
                        mime="text/csv",
                        help="Download this file, then upload it in the sidebar to visualize the data"
                    )
                except FileNotFoundError:
                    st.info("Sample file will be available when app is properly deployed")

if __name__ == "__main__":
    main()