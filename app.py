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

# ---------- STATUS ----------
def update_status():  # record status first, then book status
    books = st.session_state["books"]
    records = st.session_state["records"]
    # Step 1: check every active record against today's date.
    for i in records.index:
        if records.loc[i, "status"].strip() in ["Borrowed", "Overdue"]:
            try:
                due_date = date.fromisoformat(str(records.loc[i, "due_date"]))
            except ValueError:
                due_date = date.min  # bad date: treat it as overdue, never as available
            records.loc[i, "status"] = "Overdue" if due_date < date.today() else "Borrowed"
    # Step 2: set each book's status from its active records (Overdue wins).
    for i in books.index:
        status = "Available"
        for j in records.index:
            if records.loc[j, "book_id"] == books.loc[i, "book_id"] and records.loc[j, "status"] in ["Borrowed", "Overdue"]:
                if status != "Overdue":
                    status = records.loc[j, "status"]
        books.loc[i, "status"] = status

def save_and_refresh():  # run this after every change to the data
    update_status()
    save_data()
    
# ---------- HELPERS: small functions used by the book actions and the screens ----------
def next_id(df, column):  # the next free ID is the biggest ID + 1
    return 1 if df.empty else int(df[column].max()) + 1

def get_active_records():  # records that are still borrowed (not returned yet)
    records = st.session_state["records"]
    return records[records["status"].isin(["Borrowed", "Overdue"])]

def find_active_record(book_id):  # returns (row index, error message); index is None on error
    active = get_active_records()
    active = active[active["book_id"] == book_id]
    if len(active) == 0: return None, "This book is not currently borrowed."
    if len(active) > 1: return None, "This book has more than one active borrowing record."
    return active.index[0], ""

def show_result(result):  # result is (success, message) from an action function below
    success, message = result
    if success:
        st.session_state["success_message"] = message  # shown after the rerun
        st.rerun()  # rerun so the dashboard numbers update right away
    st.error(message)

# ---------- BOOK ACTIONS: each one checks the input, changes the data, and returns (success, message) ----------
def add_book(title, author):  # add a new book to the catalog
    title, author = title.strip(), author.strip()
    if title == "" or author == "": return False, "Please enter the book title and author."
    books = st.session_state["books"]
    duplicate = (books["title"].str.lower() == title.lower()) & (books["author"].str.lower() == author.lower())
    if duplicate.any(): return False, "This book is already in the catalog."
    new_book = pd.DataFrame([[next_id(books, "book_id"), title, author, "Available"]], columns=BOOK_COLUMNS)
    st.session_state["books"] = pd.concat([books, new_book], ignore_index=True)
    save_and_refresh()
    return True, "Book added successfully."

def borrow_book(book_id, borrower, borrow_date):  # create a new borrowing record
    borrower = borrower.strip()
    books = st.session_state["books"]
    match = books[books["book_id"] == book_id]
    if len(match) == 0: return False, "Please select a book."
    book = match.iloc[0]
    if book["status"] != "Available": return False, "This book is not available."
    if len(borrower) < 2 or not any(letter.isalpha() for letter in borrower):
        return False, "Please enter a valid borrower name."
    if borrow_date > date.today(): return False, "The borrowing date cannot be in the future."
    due_date = borrow_date + timedelta(days=LOAN_DAYS)
    records = st.session_state["records"]
    new_record = pd.DataFrame([[next_id(records, "record_id"), book_id, book["title"], borrower,
                                str(borrow_date), str(due_date), "", "Borrowed"]], columns=RECORD_COLUMNS)
    st.session_state["records"] = pd.concat([records, new_record], ignore_index=True)
    save_and_refresh()
    return True, "Book borrowed. Due date: " + due_date.strftime("%B %d, %Y")

def return_book(book_id, return_date):  # close the active record and report if it was late
    records = st.session_state["records"]
    index, error = find_active_record(book_id)
    if index is None: return False, error
    try:
        borrow_date = date.fromisoformat(str(records.loc[index, "borrow_date"]))
        due_date = date.fromisoformat(str(records.loc[index, "due_date"]))
    except ValueError:
        return False, "The borrowing or due date is invalid."
    if return_date > date.today(): return False, "The return date cannot be in the future."
    if return_date < borrow_date: return False, "The return date cannot be before the borrowing date."
    records.loc[index, ["return_date", "status"]] = [str(return_date), "Returned"]
    save_and_refresh()
    late_days = (return_date - due_date).days
    if late_days > 0:
        return True, "Book returned " + str(late_days) + " day(s) late."
    return True, "Book returned on time."

def renew_book(book_id):  # push the due date back by one loan period
    records = st.session_state["records"]
    index, error = find_active_record(book_id)
    if index is None: return False, error
    try:
        due_date = date.fromisoformat(str(records.loc[index, "due_date"]))
    except ValueError:
        return False, "The due date is invalid."
    due_date = max(due_date, date.today())  # overdue books are renewed from today
    new_due_date = due_date + timedelta(days=LOAN_DAYS)
    records.loc[index, "due_date"] = str(new_due_date)
    save_and_refresh()
    return True, "Book renewed. New due date: " + new_due_date.strftime("%B %d, %Y")

# ---------- DASHBOARD ----------
def show_dashboard():
    books = st.session_state["books"]
    available = int((books["status"] == "Available").sum())
    overdue = int((books["status"] == "Overdue").sum())
    borrowed = len(books) - available  # includes overdue books
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Books", len(books))
    col2.metric("Available Books", available)
    col3.metric("Borrowed Books (including overdue)", borrowed)
    col4.metric("Overdue Books", overdue)
    st.subheader("Available vs. Borrowed Books")
    chart_data = pd.DataFrame({"Status": ["Available", "Borrowed (includes overdue)"], "Books": [available, borrowed]})
    st.bar_chart(chart_data, x="Status", y="Books")

# ---------- CATALOG TAB ----------
def show_catalog():
    st.subheader("Book Catalog")
    search = st.text_input("Search title, author, or borrower").strip()
    status_filter = st.selectbox("Filter by status", ["All", "Available", "Borrowed", "Overdue"])
    books = st.session_state["books"].copy()  # copy so the extra columns below are not saved
    active = get_active_records()
    loan_columns = ["borrower", "borrow_date", "due_date"]
    for column in loan_columns:
        books[column] = ""
    for i in books.index:  # who has each book right now?
        for j in active.index:
            if active.loc[j, "book_id"] == books.loc[i, "book_id"]:
                books.loc[i, loan_columns] = active.loc[j, loan_columns].values
    if status_filter != "All":
        books = books[books["status"] == status_filter]
    if search != "":  # the search matches the title, the author, or the borrower
        in_title = books["title"].str.contains(search, case=False, regex=False)
        in_author = books["author"].str.contains(search, case=False, regex=False)
        in_borrower = books["borrower"].str.contains(search, case=False, regex=False)
        books = books[in_title | in_author | in_borrower]
    books = books.rename(columns={"book_id": "ID", "title": "Title", "author": "Author", "status": "Status",
                                  "borrower": "Borrower", "borrow_date": "Borrowed On", "due_date": "Due Date"})
    st.write(str(len(books)) + " book(s) found.")
    st.dataframe(books, hide_index=True, use_container_width=True)

# ---------- FORM TABS ----------
def show_add_book():
    st.subheader("Add a New Book")
    with st.form("add_book_form"):  # a form sends all its inputs together when the button is clicked
        title = st.text_input("Book title")
        author = st.text_input("Author")
        submitted = st.form_submit_button("Add Book")
    if submitted:
        show_result(add_book(title, author))

def show_borrow_book():
    st.subheader("Borrow a Book")
    books = st.session_state["books"]
    available = books[books["status"] == "Available"]
    if available.empty:
        st.info("There are no available books.")
        return
    options = {available.loc[i, "title"] + " - " + available.loc[i, "author"]: int(available.loc[i, "book_id"]) for i in available.index}
    with st.form("borrow_book_form"):
        choice = st.selectbox("Select a book", list(options.keys()))
        borrower = st.text_input("Borrower name")
        borrow_date = st.date_input("Borrowing date", value=date.today(), max_value=date.today())
        st.caption("Books must be returned within 7 days.")
        submitted = st.form_submit_button("Borrow Book")
    if submitted:
        show_result(borrow_book(options[choice], borrower, borrow_date))

def show_return_or_renew(action):  # action is "return" or "renew"; the two tabs are almost the same
    st.subheader("Return a Book" if action == "return" else "Renew a Borrowed Book")
    active = get_active_records()
    if active.empty:
        st.info("There are no borrowed books." if action == "return" else "There are no borrowed books to renew.")
        return
    options = {active.loc[i, "title"] + " - " + active.loc[i, "borrower"] + " (Due: " + str(active.loc[i, "due_date"]) + ")":
               int(active.loc[i, "book_id"]) for i in active.index}
    with st.form(action + "_book_form"):
        choice = st.selectbox("Select a borrowed book", list(options.keys()))
        if action == "return":
            return_date = st.date_input("Return date", value=date.today(), max_value=date.today())
        submitted = st.form_submit_button("Return Book" if action == "return" else "Renew Book")
    if submitted and action == "return":
        show_result(return_book(options[choice], return_date))
    elif submitted:
        show_result(renew_book(options[choice]))

# ---------- RECORDS TAB ----------
def show_records():
    st.subheader("Borrowing Records")
    records = st.session_state["records"].copy()
    choice = st.selectbox("Filter records", ["All", "Borrowed", "Overdue", "Returned"])
    if choice != "All":
        records = records[records["status"] == choice]
    records = records.rename(columns={"record_id": "Record ID", "book_id": "Book ID", "title": "Title",
                                      "borrower": "Borrower", "borrow_date": "Borrowed On", "due_date": "Due Date",
                                      "return_date": "Returned On", "status": "Status"})
    records = records.sort_values("Record ID", ascending=False)  # newest first
    st.dataframe(records, hide_index=True, use_container_width=True)
    # to_csv() without a file name gives back the CSV text, which the download button needs
    st.download_button("Download Records as CSV", records.to_csv(index=False).encode("utf-8"),
                       file_name="borrowing_records.csv", mime="text/csv")

# ---------- MAIN ----------
def main():
    st.set_page_config(page_title="Library Borrowing System", page_icon="📚", layout="wide")
    if "books" not in st.session_state:  # first run of this session: load the data once
        st.session_state["books"], st.session_state["records"] = load_data()
    save_and_refresh()  # recalculate statuses so overdue books are always up to date
    st.title("📚 Library Borrowing System")
    message = st.session_state.pop("success_message", None)  # message saved by show_result()
    if message:
        st.success(message)
    if st.session_state.pop("reset_message", False):
        st.success("Sample data has been restored.")
    show_dashboard()
    st.divider()
    tabs = st.tabs(["Catalog", "Add Book", "Borrow", "Return", "Renew", "Records"], on_change="rerun", key="main_tabs")
    with tabs[0]: show_catalog()
    with tabs[1]: show_add_book()
    with tabs[2]: show_borrow_book()
    with tabs[3]: show_return_or_renew("return")
    with tabs[4]: show_return_or_renew("renew")
    with tabs[5]: show_records()
    with st.sidebar:  # sidebar: info and the reset button
        st.header("About")
        st.write("Books can be borrowed for 7 days.")
        st.divider()
        st.subheader("Reset Data")
        confirm = st.checkbox("Confirm")  # the button stays disabled until this is checked
        if st.button("Reset Data", disabled=not confirm):
            st.session_state["books"], st.session_state["records"] = create_sample_data()
            save_and_refresh()
            st.session_state["reset_message"] = True
            st.rerun()

if __name__ == "__main__":
    main()