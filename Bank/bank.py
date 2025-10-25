import streamlit as st
import mysql.connector
from mysql.connector import errorcode
from datetime import datetime

# Database configuration
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "Jananisri@123",
    "database": "jananidb"
}

def init_connection():
    """Create a connection pool that can be reused"""
    return mysql.connector.connect(**DB_CONFIG)

def setup_database():
    """Initialize database and tables"""
    try:
        conn = mysql.connector.connect(
            host=DB_CONFIG["host"],
            port=DB_CONFIG["port"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"]
        )
        cur = conn.cursor()
        
        # Create database and table
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}`")
        cur.execute(f"USE `{DB_CONFIG['database']}`")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                account_holder VARCHAR(100) NOT NULL,
                balance DECIMAL(10,2) NOT NULL,
                pin CHAR(4) NOT NULL,
                created_at DATETIME NOT NULL,
                UNIQUE KEY unique_holder (account_holder)
            )
        """)
        conn.commit()
    except mysql.connector.Error as err:
        st.error(f"Database setup error: {err}")
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals(): conn.close()

def create_account(name, initial_deposit, pin):
    try:
        if not name or not str(initial_deposit).replace('.','',1).isdigit():
            return "Please provide a name and valid deposit amount."
        if not pin.isdigit() or len(pin) != 4:
            return "Please provide a valid 4-digit PIN."
            
        conn = init_connection()
        cur = conn.cursor()
        
        # Check for duplicate name
        cur.execute("SELECT id FROM accounts WHERE account_holder = %s", (name,))
        if cur.fetchone():
            return "An account with this name already exists."
            
        # Create account
        cur.execute("""
            INSERT INTO accounts (account_holder, balance, pin, created_at)
            VALUES (%s, %s, %s, %s)
        """, (name, float(initial_deposit), pin, datetime.now()))
        conn.commit()
        return f"Account created successfully! ID: {cur.lastrowid}"
    except mysql.connector.Error as err:
        return f"Error: {err}"
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals(): conn.close()

def view_accounts():
    try:
        conn = init_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, account_holder, balance, created_at 
            FROM accounts ORDER BY id
        """)
        return cur.fetchall()
    except mysql.connector.Error as err:
        st.error(f"Error: {err}")
        return []
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals(): conn.close()

def perform_transaction(account_id, pin, amount, is_deposit=True):
    try:
        conn = init_connection()
        cur = conn.cursor()
        
        # Verify account and get balance
        cur.execute("SELECT balance FROM accounts WHERE id=%s AND pin=%s", (account_id, pin))
        result = cur.fetchone()
        if not result:
            return "Invalid account ID or PIN."
            
        current_balance = float(result[0])
        if not is_deposit and amount > current_balance:
            return "Insufficient funds."
            
        new_balance = current_balance + amount if is_deposit else current_balance - amount
        cur.execute("UPDATE accounts SET balance=%s WHERE id=%s", (new_balance, account_id))
        conn.commit()
        
        action = "Deposit" if is_deposit else "Withdrawal"
        return f"{action} successful. New balance: ${new_balance:.2f}"
    except mysql.connector.Error as err:
        return f"Error: {err}"
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals(): conn.close()

def main():
    st.title("Bank Account Management System")
    
    # Initialize database
    setup_database()
    
    # Sidebar menu
    menu = st.sidebar.selectbox(
        "Choose Operation",
        ["Create Account", "View Accounts", "Deposit", "Withdraw"]
    )
    
    if menu == "Create Account":
        st.header("Create New Account")
        with st.form("create_account"):
            name = st.text_input("Account Holder Name")
            deposit = st.number_input("Initial Deposit", min_value=0.0)
            pin = st.text_input("PIN (4 digits)", type="password")
            submit = st.form_submit_button("Create Account")
            
            if submit:
                result = create_account(name, deposit, pin)
                st.write(result)
                
    elif menu == "View Accounts":
        st.header("All Accounts")
        accounts = view_accounts()
        if accounts:
            for acc in accounts:
                st.write(f"ID: {acc[0]} | Holder: {acc[1]} | Balance: ${acc[2]:.2f} | Created: {acc[3]}")
        else:
            st.write("No accounts found.")
            
    elif menu == "Deposit":
        st.header("Deposit Money")
        with st.form("deposit"):
            acc_id = st.text_input("Account ID")
            pin = st.text_input("PIN", type="password")
            amount = st.number_input("Amount to Deposit", min_value=0.01)
            submit = st.form_submit_button("Deposit")
            
            if submit:
                result = perform_transaction(acc_id, pin, amount, is_deposit=True)
                st.write(result)
                
    elif menu == "Withdraw":
        st.header("Withdraw Money")
        with st.form("withdraw"):
            acc_id = st.text_input("Account ID")
            pin = st.text_input("PIN", type="password")
            amount = st.number_input("Amount to Withdraw", min_value=0.01)
            submit = st.form_submit_button("Withdraw")
            
            if submit:
                result = perform_transaction(acc_id, pin, amount, is_deposit=False)
                st.write(result)

if __name__ == "__main__":
    main()