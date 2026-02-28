import oracledb
import pandas as pd
from datetime import datetime
import os
import smtplib
import configparser
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

# ============================================
# CONFIGURATION
# ============================================
DB_USER = "sys"
DB_PASSWORD = "Hyderabad@2025"
DB_DSN = "localhost:1521/orcl"
DB_MODE = oracledb.SYSDBA

OUTPUT_FOLDER = "output"

# ============================================
# HELPER FUNCTIONS
# ============================================

def create_output_folder():
    """Create output folder if doesn't exist"""
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)
        print(f"✓ Created folder: {OUTPUT_FOLDER}")

def fetch_order_data():
    """Connect to Oracle and fetch order data"""
    print("Connecting to Oracle...")
    
    connection = oracledb.connect(
        user=DB_USER,
        password=DB_PASSWORD,
        dsn=DB_DSN,
        mode=DB_MODE
    )
    print("✓ Connected successfully!")
    
    query = """
        SELECT 
            order_number,
            customer_name,
            order_date,
            order_amount,
            status,
            payment_status,
            ship_date,
            region
        FROM practice_orders
        WHERE order_date >= SYSDATE - 30
        ORDER BY order_date DESC
    """
    
    print("Fetching order data...")
    df = pd.read_sql(query, connection)
    print(f"✓ Found {len(df)} orders")
    
    connection.close()
    return df

def create_summary(df):
    """Generate summary statistics"""
    summary = {
        'Metric': [
            'Total Orders',
            'Total Amount',
            'Average Order Value',
            'Shipped Orders',
            'Pending Orders',
            'Unpaid Orders'
        ],
        'Value': [
            len(df),
            f"₹{df['ORDER_AMOUNT'].sum():,.2f}",
            f"₹{df['ORDER_AMOUNT'].mean():,.2f}",
            len(df[df['STATUS'] == 'SHIPPED']),
            len(df[df['STATUS'] == 'PENDING']),
            len(df[df['PAYMENT_STATUS'] == 'UNPAID'])
        ]
    }
    return pd.DataFrame(summary)

def create_alerts(df):
    """Flag high-value unpaid orders"""
    alerts = df[
        (df['ORDER_AMOUNT'] > 150000) & 
        (df['PAYMENT_STATUS'] == 'UNPAID')
    ].copy()
    
    return alerts.sort_values('ORDER_AMOUNT', ascending=False)

def create_region_summary(df):
    """Summarize by region"""
    region_summary = df.groupby('REGION').agg({
        'ORDER_NUMBER': 'count',
        'ORDER_AMOUNT': ['sum', 'mean']
    }).round(2)
    
    region_summary.columns = ['Order Count', 'Total Amount', 'Avg Amount']
    return region_summary.reset_index()

def export_to_excel(df, summary_df, alerts_df, region_df):
    """Export all data to Excel"""
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{OUTPUT_FOLDER}/order_report_{timestamp}.xlsx"
    
    print("Creating Excel report...")
    
    df_export = df.copy()
    for col in df_export.columns:
        if str(df_export[col].dtype).startswith('datetime'):
            df_export[col] = df_export[col].dt.strftime('%Y-%m-%d')
    
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        df_export.to_excel(writer, sheet_name='All Orders', index=False)
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        region_df.to_excel(writer, sheet_name='By Region', index=False)
        
        if len(alerts_df) > 0:
            alerts_df.to_excel(writer, sheet_name='Alerts', index=False)
        else:
            pd.DataFrame({'Message': ['No high-value unpaid orders']}).to_excel(
                writer, sheet_name='Alerts', index=False
            )
    
    print(f"✓ Report generated: {filename}")
    return filename

# ============================================
# EMAIL FUNCTION
# ============================================

def send_email_with_attachment(filename, total_orders, total_amount):
    """Send Excel report via email"""
    print("Sending email...")

    try:
        config = configparser.ConfigParser()
        config.read('config.ini')
        email_config = config['EMAIL']

        sender = email_config['sender_email']
        password = email_config['sender_password']
        receiver = email_config['receiver_email']
        smtp_server = email_config['smtp_server']
        smtp_port = int(email_config['smtp_port'])

        msg = MIMEMultipart()
        today = datetime.now().strftime("%d-%b-%Y")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        msg['From'] = sender
        msg['To'] = receiver
        msg['Subject'] = f"Vivek's Daily Order Report - {today}"

        body = f"""Please find attached today's order report.

Summary:
- Total Orders: {total_orders}
- Total Amount: ₹{total_amount:,.2f}
- Report generated at: {timestamp}
"""
        msg.attach(MIMEText(body, 'plain'))

        with open(filename, "rb") as file:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(file.read())
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename="{os.path.basename(filename)}"'
            )
            msg.attach(part)

        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender, password)
        server.send_message(msg)
        server.quit()

        print(f"✓ Email sent to {receiver}")

    except Exception as e:
        print(f"✗ Email failed: {e}")

# ============================================
# MAIN FUNCTION
# ============================================

def main():
    start_time = datetime.now()

    print("=" * 50)
    print("ORDER DASHBOARD AUTOMATION")
    print("=" * 50)

    create_output_folder()
    df = fetch_order_data()

    print("Processing data...")
    summary_df = create_summary(df)
    alerts_df = create_alerts(df)
    region_df = create_region_summary(df)

    filename = export_to_excel(df, summary_df, alerts_df, region_df)

    # Send email after Excel creation
    total_orders = len(df)
    total_amount = df['ORDER_AMOUNT'].sum()
    send_email_with_attachment(filename, total_orders, total_amount)

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    print("=" * 50)
    print(f"✓ COMPLETED in {duration:.1f} seconds")
    print(f"✓ Open file: {filename}")
    print("=" * 50)

if __name__ == "__main__":
    main()