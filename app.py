from datetime import date, timedelta
import pandas as pd
import streamlit as st

# ---------- SETTINGS: column names and loan length used everywhere ----------
BOOK_COLUMNS = ["book_id", "title", "author", "status"]
RECORD_COLUMNS = ["record_id", "book_id", "title", "borrower", "borrow_date", "due_date", "return_date", "status"]
LOAN_DAYS = 7

# ---------- SAMPLE DATA ----------
def create_sample_data():  # returns (books, records) as two DataFrames
    books = pd.DataFrame([
        [1, "Noli Me Tangere", "Jose Rizal", "Available"],
        [2, "El Filibusterismo", "Jose Rizal", "Available"],
        [3, "Python Crash Course", "Eric Matthes", "Borrowed"],
        [4, "Automate the Boring Stuff with Python", "Al Sweigart", "Available"],
        [5, "Clean Code", "Robert C. Martin", "Borrowed"],
        [6, "The Pragmatic Programmer", "Andrew Hunt and David Thomas", "Available"],
        [7, "Introduction to Algorithms", "Thomas H. Cormen", "Available"],
        [8, "Data Science from Scratch", "Joel Grus", "Available"],
        [9, "Fluent Python", "Luciano Ramalho", "Borrowed"],
        [10, "Atomic Habits", "James Clear", "Available"],
    ], columns=BOOK_COLUMNS)
    today = date.today()  # dates are relative to today so the sample always has one overdue book
    records = pd.DataFrame([
        [1, 3, "Python Crash Course", "Maria Santos", str(today - timedelta(days=5)), str(today + timedelta(days=2)), "", "Borrowed"],
        [2, 5, "Clean Code", "Juan Dela Cruz", str(today - timedelta(days=20)), str(today - timedelta(days=13)), "", "Overdue"],
        [3, 9, "Fluent Python", "Ana Reyes", str(today - timedelta(days=2)), str(today + timedelta(days=5)), "", "Borrowed"],
    ], columns=RECORD_COLUMNS)
    return books, records

# ---------- SAVE AND LOAD ----------
def save_data():  # write both DataFrames to CSV (index=False leaves out the row numbers)
    try:
        st.session_state["books"].to_csv("books.csv", index=False)
        st.session_state["records"].to_csv("records.csv", index=False)
    except OSError:
        st.error("Unable to save the data.")

def load_data():  # read the CSV files; fall back to sample data if anything is wrong
    try:
        # keep_default_na=False keeps empty cells (like return_date) as "" instead of NaN
        books = pd.read_csv("books.csv", keep_default_na=False)
        records = pd.read_csv("records.csv", keep_default_na=False)
        books["book_id"] = books["book_id"].astype(int)
        records[["record_id", "book_id"]] = records[["record_id", "book_id"]].astype(int)
        return books, records
    except (FileNotFoundError, ValueError, KeyError, pd.errors.EmptyDataError):
        st.info("Sample data has been loaded.")
        return create_sample_data()
