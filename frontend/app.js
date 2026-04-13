// ============================================================
// FILE: app.js
// PURPOSE: Frontend JavaScript — controls the entire UI
// DESCRIPTION: This is a Single Page Application (SPA).
//   Instead of loading separate HTML pages, we dynamically
//   generate and swap HTML content using JavaScript.
//
// PAGES/VIEWS:
//   1. Login Page     - user enters username & password
//   2. Register Page  - new users create an account
//   3. Dashboard      - shows expenses, add/delete expenses
//
// HOW IT WORKS:
//   - We maintain a "state" object that tracks the current view,
//     the user's token, and the list of expenses.
//   - The render() function checks the state and displays the
//     correct page by injecting HTML into the #app div.
//   - API calls are made using the Fetch API to communicate
//     with the FastAPI backend.
// ============================================================


// --- Base URL for all API requests ---
// All our backend endpoints start with "/api"
const API_BASE = '/api';


// ============================================================
// APPLICATION STATE
// This object holds all the data our app needs to work.
// We use localStorage to remember the token even after page refresh.
// ============================================================
let state = {
    token: localStorage.getItem('token') || null,   // JWT token (null if not logged in)
    user: null,                                      // Current user info
    expenses: [],                                    // Array of expense objects
    view: localStorage.getItem('token') ? 'dashboard' : 'login'  // Which page to show
};

// --- Get reference to the main app container ---
const appDiv = document.getElementById('app');


// ============================================================
// MAIN RENDER FUNCTION
// This is the core of our SPA — it checks the current "view"
// in the state and renders the appropriate page.
// ============================================================
function render() {
    if (state.view === 'login') {
        appDiv.innerHTML = getLoginHTML();       // Show login page
        setupLoginListeners();                   // Attach event handlers for login form
    } else if (state.view === 'register') {
        appDiv.innerHTML = getRegisterHTML();    // Show register page
        setupRegisterListeners();                // Attach event handlers for register form
    } else if (state.view === 'dashboard') {
        appDiv.innerHTML = getDashboardHTML();   // Show dashboard page
        setupDashboardListeners();               // Attach event handlers for dashboard
        fetchExpenses();                         // Load expenses from the backend
        setTimeout(() => lucide.createIcons(), 0);  // Render Lucide icons after DOM update
    }
}


// ============================================================
// PAGE 1: LOGIN PAGE HTML
// Returns the HTML string for the login form.
// ============================================================
function getLoginHTML() {
    return `
    <div class="auth-container">
        <div class="glass-panel auth-box">
            <h2 class="app-title" style="text-align: center; margin-bottom: 2rem;">Welcome Back</h2>
            <form id="loginForm">
                <div class="form-group">
                    <label class="form-label">Username</label>
                    <input type="text" id="username" class="form-input" required placeholder="Enter username">
                </div>
                <div class="form-group">
                    <label class="form-label">Password</label>
                    <input type="password" id="password" class="form-input" required placeholder="Enter password (weekly login)">
                </div>
                <button type="submit" class="btn btn-primary">Login</button>
                <div id="loginError" class="error-message"></div>
            </form>
            <div class="switch-auth">
                Don't have an account? <a id="goToRegister">Register</a>
            </div>
        </div>
    </div>
    `;
}


// ============================================================
// PAGE 2: REGISTER PAGE HTML
// Returns the HTML string for the registration form.
// ============================================================
function getRegisterHTML() {
    return `
    <div class="auth-container">
        <div class="glass-panel auth-box">
            <h2 class="app-title" style="text-align: center; margin-bottom: 2rem;">Create Account</h2>
            <form id="registerForm">
                <div class="form-group">
                    <label class="form-label">Username</label>
                    <input type="text" id="regUsername" class="form-input" required placeholder="Choose a username">
                </div>
                <div class="form-group">
                    <label class="form-label">Password</label>
                    <input type="password" id="regPassword" class="form-input" required placeholder="Create a password">
                </div>
                <button type="submit" class="btn btn-primary">Register</button>
                <div id="regError" class="error-message"></div>
            </form>
            <div class="switch-auth">
                Already have an account? <a id="goToLogin">Login</a>
            </div>
        </div>
    </div>
    `;
}


// ============================================================
// PAGE 3: DASHBOARD PAGE HTML
// This is the main page after login. It shows:
//   - Total weekly spending (sum of all expenses)
//   - A form to add new expenses
//   - A list of all recorded expenses with delete buttons
// ============================================================
function getDashboardHTML() {
    // Calculate total spending by summing all expense amounts
    // reduce() iterates through the array and accumulates the total
    // toFixed(2) formats the number to 2 decimal places
    const total = state.expenses.reduce((acc, curr) => acc + curr.amount, 0).toFixed(2);
    
    return `
    <!-- Top Header Bar with App Title and Logout Button -->
    <div class="app-header glass-panel" style="margin: 2rem auto; max-width: 1200px; border-radius: 20px;">
        <div class="app-title">Expense Tracker Pro</div>
        <button id="logoutBtn" class="logout-btn">
            <i data-lucide="log-out"></i> Logout
        </button>
    </div>

    <div class="dashboard">
        <div class="dashboard-grid">
            <!-- LEFT COLUMN: Summary + Add Expense Form -->
            <div>
                <div class="glass-panel" style="position: sticky; top: 2rem;">
                    <!-- Weekly Spending Summary -->
                    <div class="summary-card">
                        <div style="color: var(--text-muted); font-weight: 500;">Total Weekly Spending</div>
                        <div class="summary-total">₹${total}</div>
                    </div>
                    
                    <!-- Add New Expense Form -->
                    <h3 style="margin-bottom: 1.5rem; font-weight: 600;">Add New Expense</h3>
                    <form id="expenseForm">
                        <div class="form-group">
                            <label class="form-label">Amount</label>
                            <input type="number" id="expAmount" step="0.01" class="form-input" required placeholder="0.00">
                        </div>
                        <div class="form-group">
                            <label class="form-label">Category</label>
                            <select id="expCategory" class="form-select" required>
                                <option value="Housing">Housing</option>
                                <option value="Food">Food</option>
                                <option value="Transportation">Transportation</option>
                                <option value="Utilities">Utilities</option>
                                <option value="Entertainment">Entertainment</option>
                                <option value="Healthcare">Healthcare</option>
                                <option value="Other">Other</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label class="form-label">Description (Optional)</label>
                            <input type="text" id="expDesc" class="form-input" placeholder="What was this for?">
                        </div>
                        <button type="submit" class="btn btn-primary">
                            <i data-lucide="plus-circle"></i> Add Expense
                        </button>
                    </form>
                </div>
            </div>

            <!-- RIGHT COLUMN: List of Recent Expenses -->
            <div>
                <div class="glass-panel">
                    <h3 style="font-weight: 600;">Recent Expenses</h3>
                    <div class="expense-list" id="expenseList">
                        <!-- Show message if no expenses exist yet -->
                        ${state.expenses.length === 0 ? '<div style="text-align: center; color: var(--text-muted); padding: 2rem;">No expenses recorded yet.</div>' : ''}
                        
                        <!-- Loop through each expense and create an expense card -->
                        ${state.expenses.map(exp => `
                            <div class="expense-item">
                                <div class="expense-details">
                                    <div class="expense-category">
                                        ${getCategoryIcon(exp.category)}
                                        ${exp.category}
                                    </div>
                                    <div class="expense-text">${exp.description || ''}</div>
                                    <div class="expense-date">${new Date(exp.date).toLocaleDateString()}</div>
                                </div>
                                <div class="expense-actions">
                                    <div class="expense-amount">₹${exp.amount.toFixed(2)}</div>
                                    <button class="btn btn-danger" onclick="deleteExpense(${exp.id})" title="Delete">
                                        <i data-lucide="trash-2" style="width: 18px; height: 18px;"></i>
                                    </button>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>
            </div>
        </div>
    </div>
    `;
}


// ============================================================
// HELPER: Get the icon for each expense category
// Maps each category name to a Lucide icon component.
// ============================================================
function getCategoryIcon(category) {
    const icons = {
        'Housing': '<i data-lucide="home"></i>',
        'Food': '<i data-lucide="coffee"></i>',
        'Transportation': '<i data-lucide="car"></i>',
        'Utilities': '<i data-lucide="zap"></i>',
        'Entertainment': '<i data-lucide="film"></i>',
        'Healthcare': '<i data-lucide="heart-pulse"></i>',
        'Other': '<i data-lucide="tag"></i>'
    };
    return icons[category] || icons['Other'];  // Default to "Other" if category not found
}


// ============================================================
// HELPER: Handle Authentication Errors (token expired)
// When the JWT token expires (after 7 days), this function
// clears the session and redirects to the login page.
// ============================================================
function handleAuthError() {
    localStorage.removeItem('token');    // Remove expired token from browser storage
    state.token = null;                  // Clear token from app state
    state.view = 'login';                // Switch to login page
    render();                            // Re-render the page
    alert('Your session has expired. Weekly identity confirmation is required. Please log in again.');
}


// ============================================================
// API FUNCTION: LOGIN
// Sends username & password to the backend.
// If successful, stores the JWT token and shows the dashboard.
// ============================================================
async function login(username, password) {
    try {
        // Prepare form data (backend expects URL-encoded form, not JSON)
        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);
        
        // Send POST request to /api/login
        const res = await fetch(API_BASE + '/login', {
            method: 'POST',
            body: formData,
            headers: {'Content-Type': 'application/x-www-form-urlencoded'}
        });
        
        // If login failed, throw an error
        if (!res.ok) throw new Error('Invalid credentials');
        
        // Parse the response and store the token
        const data = await res.json();
        state.token = data.access_token;
        localStorage.setItem('token', state.token);  // Save token in browser storage
        state.view = 'dashboard';                     // Switch to dashboard
        render();                                     // Re-render the page
    } catch(err) {
        // Show error message on the login form
        document.getElementById('loginError').innerText = err.message;
    }
}


// ============================================================
// API FUNCTION: REGISTER
// Sends username & password to create a new account.
// After successful registration, redirects to the login page.
// ============================================================
async function register(username, password) {
    try {
        // Send POST request with JSON body
        const res = await fetch(API_BASE + '/register', {
            method: 'POST',
            body: JSON.stringify({username, password}),
            headers: {'Content-Type': 'application/json'}
        });
        
        // If registration failed, show the error from backend
        if (!res.ok) {
            const data = await res.json();
            throw new Error(data.detail);
        }
        
        // Registration successful — go back to login page
        state.view = 'login';
        render();
        alert('Account created! You can now log in.');
    } catch(err) {
        document.getElementById('regError').innerText = err.message;
    }
}


// ============================================================
// API FUNCTION: FETCH ALL EXPENSES
// Gets the list of expenses from the backend for the logged-in user.
// The JWT token is sent in the Authorization header for verification.
// ============================================================
async function fetchExpenses() {
    if (!state.token) return;  // Don't fetch if not logged in
    
    try {
        // Send GET request with the JWT token in the header
        const res = await fetch(API_BASE + '/expenses', {
            headers: {'Authorization': 'Bearer ' + state.token}
        });
        
        // If token expired (401 error), handle logout
        if (res.status === 401) {
            handleAuthError();
            return;
        }
        
        // Parse response and sort expenses by date (newest first)
        const data = await res.json();
        state.expenses = data.sort((a,b) => new Date(b.date) - new Date(a.date));
        
        // Re-render the dashboard with the fetched expenses
        appDiv.innerHTML = getDashboardHTML();
        setupDashboardListeners();
        setTimeout(() => lucide.createIcons(), 0);  // Render icons after DOM update
    } catch(err) {
        console.error(err);
    }
}


// ============================================================
// API FUNCTION: ADD A NEW EXPENSE
// Sends expense data to the backend and refreshes the list.
// ============================================================
async function addExpense(amount, category, description) {
    try {
        // Send POST request with expense data as JSON
        const res = await fetch(API_BASE + '/expenses', {
            method: 'POST',
            body: JSON.stringify({amount: parseFloat(amount), category, description}),
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + state.token  // Include JWT token
            }
        });
        
        // Handle expired token
        if (res.status === 401) {
            handleAuthError();
            return;
        }
        
        // Refresh the expense list after adding
        await fetchExpenses();
    } catch(err) {
        console.error(err);
    }
}


// ============================================================
// API FUNCTION: DELETE AN EXPENSE
// Asks for confirmation, then sends a DELETE request to the backend.
// ============================================================
async function deleteExpense(id) {
    // Show confirmation dialog before deleting
    if(!confirm('Are you sure you want to delete this expense?')) return;
    
    try {
        // Send DELETE request with the expense ID in the URL
        const res = await fetch(API_BASE + '/expenses/' + id, {
            method: 'DELETE',
            headers: {'Authorization': 'Bearer ' + state.token}
        });
        
        // Handle expired token
        if (res.status === 401) {
            handleAuthError();
            return;
        }
        
        // Refresh the expense list after deleting
        await fetchExpenses();
    } catch(err) {
        console.error(err);
    }
}


// ============================================================
// EVENT LISTENERS
// These functions attach click and submit handlers to buttons
// and forms after they are rendered in the DOM.
// ============================================================

// --- Login Page Event Listeners ---
function setupLoginListeners() {
    // When user submits the login form
    document.getElementById('loginForm').onsubmit = (e) => {
        e.preventDefault();  // Prevent page reload on form submit
        login(document.getElementById('username').value, document.getElementById('password').value);
    };
    // When user clicks "Register" link
    document.getElementById('goToRegister').onclick = () => {
        state.view = 'register';
        render();
    };
}

// --- Register Page Event Listeners ---
function setupRegisterListeners() {
    // When user submits the registration form
    document.getElementById('registerForm').onsubmit = (e) => {
        e.preventDefault();
        register(document.getElementById('regUsername').value, document.getElementById('regPassword').value);
    };
    // When user clicks "Login" link
    document.getElementById('goToLogin').onclick = () => {
        state.view = 'login';
        render();
    };
}

// --- Dashboard Page Event Listeners ---
function setupDashboardListeners() {
    // Logout button: clear token and go back to login
    document.getElementById('logoutBtn').onclick = () => {
        localStorage.removeItem('token');
        state.token = null;
        state.view = 'login';
        state.expenses = [];
        render();
    };
    
    // Add expense form: collect input values and call addExpense()
    const form = document.getElementById('expenseForm');
    if(form) {
        form.onsubmit = (e) => {
            e.preventDefault();
            addExpense(
                document.getElementById('expAmount').value,
                document.getElementById('expCategory').value,
                document.getElementById('expDesc').value
            );
        };
    }
}


// ============================================================
// INITIALIZATION
// ============================================================

// Make deleteExpense available globally (needed for onclick in HTML)
window.deleteExpense = deleteExpense;

// Start the app by rendering the initial page
render();
