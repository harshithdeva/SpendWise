<p align="center">
  <img src="images/Logo.png" alt="SpendWise Logo" width="300" height="300"/>
</p>
<h1 align="center">💰 SpendWise</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Flask-2.2-blue">
  <img src="https://img.shields.io/badge/Plotly-6.1-blue">
  <img src="https://img.shields.io/badge/SQLite-lightgrey">
  <img src="https://img.shields.io/badge/Built%20with-Python%203.13-blue">
</p>

<p align="center">
  A clean, interactive, and user-friendly personal finance tracker built with Flask and Plotly.
  <br><br>
  Track income, expenses, savings, and investments — all in one place.
</p>

<p align="center">
  <a href="#overview">Overview</a> •
  <a href="#installation">Installation</a> •
  <a href="#features">Features</a> •
  <a href="#usage">Usage</a> •
  <a href="#license">License</a>
</p>


## Overview

**SpendWise** is a clean and modern personal finance tracker built with Flask.  
It empowers you to **track income, expenses, savings, and investments** in a visually intuitive dashboard using Plotly charts.

Whether you're trying to manage your monthly budget, plan savings, or analyze your financial habits—SpendWise provides an elegant and interactive platform to do it all.

🎯 Key Use Cases:
- Record and categorize daily transactions
- Visualize financial health with charts
- Analyze earning, spending, and saving trends
- Plan budgets and spot overspending patterns

## Prerequisites
To fully utilize the features and capabilities of SpendWise, users must have the following prerequisites installed on their system:

1. Python 3.13 or higher
2. Flask web framework
3. Plotly for data visualization
4. Pandas for data manipulation
5. Basic understanding of HTML, CSS, and JavaScript for designing the front-end interface.

With these tools and technologies, users will be able to run the application and access its 
powerful expense tracking, analysis and visualization features.


## Project File Structure
    ```
    SpendWise/
        main.py
        support.py
        requirements.txt
        templates/
            login.html
            register.html
            home.html
            analysis.html
            export_page.html
            profile.html
            contact.html
            about.html
        static/
            css/
                style.css
            js/
                script.js
    ```

## Installation

1. Clone the repository:  
   ```bash
   git clone https://github.com/harshithdeva/Spendwise.git
   ```

2. Install the required packages:  
   ```bash
   pip install -r requirements.txt
   ```

3. Set the environment variables for the Flask secret key and Google reCAPTCHA:

   **Linux/macOS**  
   ```bash
   export FLASK_SECRET_KEY="your-secret-key"
   export RECAPTCHA_ENABLED=1
   export RECAPTCHA_SITE_KEY="your-site-key"
   export RECAPTCHA_SECRET_KEY="your-secret-key"
   ```

   **Windows (PowerShell)**  
   ```powershell
   $env:FLASK_SECRET_KEY="your-secret-key"
   $env:RECAPTCHA_ENABLED="1"
   $env:RECAPTCHA_SITE_KEY="your-site-key"
   $env:RECAPTCHA_SECRET_KEY="your-secret-key"
   ```

   > To run the app locally without reCAPTCHA keys, set `RECAPTCHA_ENABLED` to `0`.

4. Run the application:  
   ```bash
   python main.py
   ```

   The SQLite database (`expense.db`) and its tables are created automatically the first time the app starts.

## Features

### ✅ Modern, Responsive Dashboard  
Enjoy a visually appealing interface with glassmorphism-inspired cards, subtle backgrounds, and a consistent color scheme across all charts and panels.

### 🔐 Secure Authentication  
Robust login and registration system with secure password management.  

- Passwords are **hashed using Werkzeug's security module** before being stored in the database.  
- Sessions automatically expire after **20 minutes of inactivity**, with a user prompt before termination to ensure data safety.  
- Users can tick **Remember me** at login to stay logged in for longer.  
- New passwords must follow a **password policy**: 8 to 128 characters with at least one letter and one number, no common passwords, and no name or email inside.  
- Changing the password from the profile page requires the **current password**.  


### 🛡️ CSRF Protection  
All forms and delete operations are secured using CSRF tokens. The app includes CSRF protection headers for AJAX requests to prevent cross-site request forgery attacks.

### 🔐 Google reCAPTCHA v3 Integration  
SpendWise implements Google reCAPTCHA v3 to prevent spam and malicious bot activity on the login and registration pages. This helps enhance the platform’s security and reliability.

### 💼 Expense Overview & Quick Actions  
The home page provides a financial summary, recent records, and interactive tiles for earnings, spending, investments, and savings. Easily add new records using a streamlined modal form.

### 📊 Advanced Data Visualization  
Visualize your finances with interactive charts — including pie, bar, line, sunburst, scatter, and heatmap plots. All charts are styled to maintain clarity and consistency with the overall dashboard design.

### 📈 Detailed Analysis Page  
Dive deeper into your financial data through a suite of advanced, responsive plots. Layouts are optimized for readability across screen sizes.

### 🧾 Transaction Report Generator  
Users can now generate and download a CSV report of their transactions for any custom date range directly from the dashboard. This allows for offline access, budgeting, or further analysis using spreadsheet tools.

### 👤 Profile Management  
Update your name and email, or change your password, from the profile page. All changes are validated and applied instantly.

### 📬 Contact & Feedback  
Submit feedback or queries through the form on the contact page. Messages are stored in the database.





## Usage

### 🔐 1. Login Page

The login page acts as the entry point to **SpendWise** and includes:
- **User Authentication**:  
  Users can securely log in using their registered email and password.

- **Error Handling**:  
  If incorrect credentials are entered, an error message is displayed.

- **Access Restriction**:  
  The home page and other protected pages are accessible only after login.

- **Password Recovery**:  
  The **Forgot Password** option is temporarily unavailable, see below.

- **Navigation Links**:  
  Users can access the **Register** or **About** page from here.

<p align="center">
  <img src="images/Img1.png" alt="SpendWise Login Page" width="600"/>
</p>

    
### 🔑 2. Forgot Password

> 🚧 *Temporarily unavailable. The old version did not verify the email address, so it has been turned off until reset links can be sent by email.*

- Clicking **"Forgot Password"** on the login screen shows a notice with a link to the **Contact** page.
- Logged in users can still change their password from the **Profile** page.

<p align="center">
  <img src="images/Img2.png" alt="SpendWise Forgot Password Page" width="600"/>
</p>

The login page will be the gatekeeper to the webapp and responsible for securing the app by allowing access only to authorized users. With the inclusion of these features, the login page will provide a convenient, secure, and user-friendly experience for all users.

### 📝 3. Registration Page

New users can quickly register on **SpendWise** to begin tracking their finances.

- Navigate to the **Register** page via the login screen.
- Provide a **name**, **email**, and **password**. The password must follow the [password policy](#-secure-authentication).
- If the email is not already in use:
  - The user is registered and redirected to the Home page.
- If the email already exists:
  - An alert asks the user to use another email.
- Users can also navigate to the  **Login** or **Contact** page for further support.

> ✅ This ensures only unique accounts are created and simplifies onboarding.

<p align="center">
  <img src="images/Img3.png" alt="SpendWise Register Page" width="600"/>
</p>


### 🏠 Home Page

- The Home page provides a clean and organized **dashboard** that summarizes your recent financial activity.
- View **interactive charts** and statistics representing your earnings, expenses, investments, and savings.
- A **modal-based form** allows users to quickly add new transactions categorized under Earning, Spend, Investment, or Saving.
- Records are displayed in a **chronological table** for easy tracking and editing.
- Features summary tiles showing totals and balances, all styled consistently with the app's modern gradient theme.
- User can **edit or delete** any transaction directly from the dashboard.
- All plots are built using **Plotly**, making them interactive and responsive.
- This page serves as the control center for your personal finance tracking and updates in real-time.

<p align="center">
  <img src="images/Img4.png" alt="SpendWise Home Page" width="600"/>
  <img src="images/Img5.png" alt="SpendWise Home Page" width="600"/>
  <img src="images/Img13.png" alt="SpendWise Home Page" width="600"/>
  <img src="images/Img14.png" alt="SpendWise Home Page" width="600"/>
  <img src="images/Img6.png" alt="SpendWise Home Page" width="600"/>
  <img src="images/Img7.png" alt="SpendWise Home Page" width="600"/>
  <img src="images/Img8.png" alt="SpendWise Home Page" width="600"/>
</p>



### 📊 Analysis Page

- Dive deeper into your financial data using a wide range of **interactive, visually-rich charts** powered by Plotly.
- Includes **Pie Charts**, **Bar Charts**, **Line Graphs**, **Scatter Plots**, **Heatmaps**, and **Sunburst Diagrams** to help you explore trends, breakdowns, and spending behavior.
- Visualizations cover:
  - Monthly and yearly comparisons  
  - Category-wise spending and earnings  
  - Expense trends over time  
  - Proportions of income vs. saving vs. investment
- Designed to be **responsive and easy to read**, whether you're on desktop or mobile.
- Charts can be **downloaded as PNG images** for sharing or offline analysis.

> 🔒 **Note:** Only accessible when logged in. All visualizations are personalized for the logged-in user.

<p align="center">
  <img src="images/Img9.png" alt="SpendWise Analysis Page" width="600"/>
  <img src="images/Img10.png" alt="SpendWise Analysis Page" width="600"/>
</p>

### 📄 Transactions Report Page

- Generate a detailed **CSV report** of your transaction history by selecting a **start** and **end date**.
- Upon submission, the system filters all transactions within the chosen range and prepares a clean, downloadable CSV file.
- Each report includes:  
  - Date of transaction  
  - Category (Earning, Spend, Investment, Saving)  
  - Amount  
  - Note (e.g., Rent, Salary, Mutual Funds)
- Useful for **bookkeeping**, **monthly reviews**, or **financial summaries**.
- The report is user-specific and accessible only to the logged-in user.
- Ensures privacy and convenience by processing the data in-memory and triggering a download directly.

> 🧾 *CSV reports help you analyze finances offline or share them easily with accountants, family, or budgeting tools.*

<p align="center">
  <img src="images/Img15.png" alt="SpendWise Transactions Report Page" width="600"/>
</p>

### 👤 Profile Page

- View and manage your **personal details** like name and email in a clean, card-based layout.
- Update your information securely—changes are reflected instantly and validated for correctness.
- **Change your password** by entering your current password and the new one twice:
  - The current password must be correct.
  - The new password must follow the [password policy](#-secure-authentication) and be different from the current one.
- Only accessible to the **logged-in user**.
<p align="center">
  <img src="images/Img11.png" alt="SpendWise Profile Page" width="600"/>
</p>

---

### 📞 Contact Page

- Get in touch with the SpendWise team through a simple contact form.
- Submit **queries, suggestions, or feedback** directly from the interface.
- Includes fields for **name, email, phone, subject**, and **message**. Phone and subject are optional.
- Messages are saved in the `feedback` table of the database.

> 🚧 *Upcoming: Messages will also be forwarded by email once a mailer is added.*

<p align="center">
  <img src="images/Img12.png" alt="SpendWise Contact Page" width="600"/>
</p>


## License
SpendWise is open-sourced under the MIT license.

## ✅ Conclusion

**SpendWise** is more than just a budget tracker—it's your personal financial assistant. With secure authentication, rich dashboards, and insightful visualizations, SpendWise empowers users to understand, manage, and grow their finances.

Whether you're tracking daily expenses or planning long-term goals, the app offers a clean interface and actionable data to help you stay in control. As we continue to expand the feature set—including report generation, SQL migration, and AI insights—SpendWise will evolve into a full-fledged personal finance platform.

Take charge of your money—one transaction at a time.
