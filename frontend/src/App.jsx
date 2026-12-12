import { useEffect, useMemo, useState } from "react";
import API from "./api/api";
import "./App.css";

const icons = {
  grid: <><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></>,
  users: <><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/></>,
  wallet: <><path d="M20 7V5a2 2 0 0 0-2-2H5a3 3 0 0 0 0 6h15v12H5a3 3 0 0 1-3-3V6"/><path d="M16 13h4"/></>,
  receipt: <><path d="M6 2v20l3-2 3 2 3-2 3 2V2l-3 2-3-2-3 2-3-2Z"/><path d="M9 9h6M9 13h6"/></>,
  settings: <><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-1.8 1.8-.06-.06A1.7 1.7 0 0 0 16 18.34a1.7 1.7 0 0 0-1 .66l-.08.1V20h-6v-.9l-.08-.1a1.7 1.7 0 0 0-1-.66 1.7 1.7 0 0 0-1.88.34l-.06.06-1.8-1.8.06-.06A1.7 1.7 0 0 0 4.66 15a1.7 1.7 0 0 0-.66-1H3v-4h.9l.1-.08a1.7 1.7 0 0 0 .66-1A1.7 1.7 0 0 0 4.32 7l-.06-.06 1.8-1.8.06.06A1.7 1.7 0 0 0 8 5.66a1.7 1.7 0 0 0 1-.66V5h6v.9l.08.1a1.7 1.7 0 0 0 1 .66 1.7 1.7 0 0 0 1.88-.34l.06-.06 1.8 1.8-.06.06A1.7 1.7 0 0 0 19.34 9c.08.38.3.72.66 1H20v4h-.9l-.1.08a1.7 1.7 0 0 0-.66 1Z"/></>,
  search: <><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></>,
  bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></>,
  plus: <><path d="M12 5v14M5 12h14"/></>,
  download: <><path d="M12 3v12m0 0 4-4m-4 4-4-4"/><path d="M5 21h14"/></>,
  refresh: <><path d="M20 11a8 8 0 1 0-2.34 5.66"/><path d="M20 4v7h-7"/></>,
  more: <><circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/></>,
  close: <><path d="m6 6 12 12M18 6 6 18"/></>,
};

function Icon({ name, size = 20 }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{icons[name]}</svg>;
}

function App() {
  const [authChecked, setAuthChecked] = useState(false);
  const [authenticated, setAuthenticated] = useState(false);
  const [currentUser, setCurrentUser] = useState("");
  const [loginError, setLoginError] = useState("");
  const [students, setStudents] = useState([]);
  const [fees, setFees] = useState([]);
  const [dashboard, setDashboard] = useState({});
  const [activeView, setActiveView] = useState("overview");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [modal, setModal] = useState(null);
  const [formError, setFormError] = useState("");

  useEffect(() => {
    async function checkAuth() {
      try {
        const response = await API.get("/auth/status/");
        setAuthenticated(response.data.authenticated);
        setCurrentUser(response.data.username || "");
      } catch {
        setAuthenticated(false);
      } finally {
        setAuthChecked(true);
      }
    }
    checkAuth();
  }, []);

  async function login(event) {
    event.preventDefault();
    setLoginError("");
    const form = new FormData(event.currentTarget);
    try {
      const response = await API.post("/auth/login/", {
        username: form.get("username"),
        password: form.get("password"),
      });
      setAuthenticated(true);
      setCurrentUser(response.data.username);
      setLoading(true);
    } catch (err) {
      setLoginError(err.response?.data?.error || "Could not log in.");
    }
  }

  async function logout() {
    try {
      await API.post("/auth/logout/");
    } finally {
      setAuthenticated(false);
      setCurrentUser("");
      setModal(null);
    }
  }

  async function loadData(showRefresh = false) {
    if (showRefresh) setRefreshing(true);
    try {
      const [studentsResponse, dashboardResponse, feesResponse] = await Promise.all([
        API.get("/students/"),
        API.get("/students/dashboard/api/"),
        API.get("/students/fees/api/"),
      ]);
      const studentData = studentsResponse.data;
      const feeData = feesResponse.data;
      setStudents(Array.isArray(studentData) ? studentData : studentData.results || []);
      setDashboard(dashboardResponse.data || {});
      setFees(Array.isArray(feeData) ? feeData : feeData.results || []);
      setError("");
    } catch (err) {
      console.error("Dashboard error:", err);
      setError("Unable to load dashboard records. Check that Django is running.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    if (!authenticated) return;
    const timeoutId = window.setTimeout(() => {
      loadData();
    }, 0);
    return () => window.clearTimeout(timeoutId);
  }, [authenticated]);

  const money = (value) => `KES ${Number(value || 0).toLocaleString("en-KE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const totalPaid = fees.reduce((sum, fee) => sum + Number(fee.amount_paid || 0), 0);
  const totalBalance = fees.reduce((sum, fee) => sum + Number(fee.outstanding_balance ?? fee.balance ?? Number(fee.total_fees || fee.amount_due || 0) - Number(fee.amount_paid || 0)), 0);
  const totalStudents = dashboard.total_students ?? students.length;
  const collectedFees = dashboard.total_paid ?? dashboard.total_fees_collected ?? totalPaid;
  const outstandingFees = dashboard.outstanding_fees ?? totalBalance;
  const recentPayments = Array.isArray(dashboard.recent_payments) ? dashboard.recent_payments : [];

  const filteredStudents = useMemo(() => students.filter((student) => [student.registration_number, student.first_name, student.last_name, student.course].join(" ").toLowerCase().includes(query.toLowerCase())), [students, query]);
  const filteredFees = useMemo(() => fees.filter((fee) => [fee.student_name, fee.registration_number, fee.academic_year, fee.status].join(" ").toLowerCase().includes(query.toLowerCase())), [fees, query]);

  async function saveStudent(event) {
    event.preventDefault();
    setFormError("");
    const form = new FormData(event.currentTarget);
    const payload = {
      registration_number: form.get("registration_number"),
      first_name: form.get("first_name"),
      last_name: form.get("last_name"),
      email: form.get("email"),
      phone_number: form.get("phone_number"),
      course: form.get("course"),
      year_of_study: Number(form.get("year_of_study")),
    };
    try {
      if (modal.type === "edit") await API.put(`/students/${modal.student.id}/`, payload);
      else await API.post("/students/", payload);
      setModal(null);
      await loadData();
    } catch (err) {
      setFormError(err.response?.data ? Object.values(err.response.data).flat().join(" ") : "Could not save student.");
    }
  }

  async function deleteStudent(student) {
    if (!window.confirm(`Delete ${student.first_name} ${student.last_name}?`)) return;
    try {
      await API.delete(`/students/${student.id}/`);
      await loadData();
    } catch {
      setError("Could not delete the student.");
    }
  }

  async function payFee(event) {
    event.preventDefault();
    setFormError("");
    const form = new FormData(event.currentTarget);
    const fee = modal.fee;
    try {
      const response = await API.post(`/students/pay/${fee.id}/`, {
        phone_number: form.get("phone_number"),
        amount: form.get("amount"),
      });
      const checkoutRequestId = response.data.CheckoutRequestID;
      setModal({
        type: "payment-status",
        fee,
        checkoutRequestId,
        status: "PENDING",
      });

      const pollStatus = async () => {
        try {
          const statusResponse = await API.get(
            `/students/mpesa/status/${encodeURIComponent(checkoutRequestId)}/`,
          );
          const status = statusResponse.data.status;
          setModal((current) =>
            current?.checkoutRequestId === checkoutRequestId
              ? { ...current, status, confirmation: statusResponse.data }
              : current,
          );
          if (status === "PENDING") return false;
          await loadData();
          return true;
        } catch {
          return false;
        }
      };

      let attempts = 0;
      const intervalId = window.setInterval(async () => {
        attempts += 1;
        const finished = await pollStatus();
        if (finished || attempts >= 60) window.clearInterval(intervalId);
      }, 3000);
    } catch (err) {
      const data = err.response?.data;
      setFormError(
        data?.provider_error?.errorMessage ||
        data?.error ||
        "Could not start the M-PESA payment.",
      );
    }
  }

  function exportCsv() {
    const rows = [
      ["Registration", "Name", "Course", "Year"],
      ...filteredStudents.map((student) => [student.registration_number, `${student.first_name || ""} ${student.last_name || ""}`.trim(), student.course, student.year_of_study]),
    ];
    const csv = rows.map((row) => row.map((value) => `"${String(value ?? "").replaceAll('"', '""')}"`).join(",")).join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8;" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "students.csv";
    link.click();
    URL.revokeObjectURL(url);
  }

  const navItems = [
    ["overview", "Overview", "grid"],
    ["students", "Students", "users"],
    ["fees", "Fee management", "wallet"],
    ["payments", "Payments", "receipt"],
  ];

  if (!authChecked) {
    return <div className="loading-screen"><div className="loader"/><p>Checking administrator session…</p></div>;
  }

  if (!authenticated) {
    return (
      <main className="login-page">
        <section className="login-card">
          <div className="login-brand"><div className="brand-mark">U</div><div><strong>UniFlow</strong><span>Management</span></div></div>
          <div className="login-heading"><h1>Administrator login</h1><p>Sign in to manage students and fee payments.</p></div>
          <form className="login-form" onSubmit={login}>
            <label>Username<input name="username" autoComplete="username" required autoFocus/></label>
            <label>Password<input name="password" type="password" autoComplete="current-password" required/></label>
            {loginError && <p className="form-error">{loginError}</p>}
            <button type="submit" className="primary-button">Sign in</button>
          </form>
        </section>
      </main>
    );
  }

  if (loading) {
    return <div className="loading-screen"><div className="loader"/><p>Preparing your workspace…</p></div>;
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark">U</div><div><strong>UniFlow</strong><span>Management</span></div></div>
        <nav className="nav">
          <p className="nav-label">Workspace</p>
          {navItems.map(([id, label, icon]) => (
            <button key={id} className={activeView === id ? "nav-item active" : "nav-item"} onClick={() => { setActiveView(id); setQuery(""); }}>
              <Icon name={icon}/><span>{label}</span>
              {id === "students" && <small>{totalStudents}</small>}
            </button>
          ))}
          <p className="nav-label nav-label-secondary">System</p>
          <button className="nav-item" onClick={() => setActiveView("settings")}><Icon name="settings"/><span>Settings</span></button>
        </nav>
        <div className="user-card">
          <div className="avatar">KW</div>
          <div className="user-info"><strong>{currentUser || "Campus Admin"}</strong><span>Administrator</span></div>
          <button type="button" className="logout-button" onClick={logout} title="Sign out">Logout</button>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="page-heading">
            <span>{navItems.find(([id]) => id === activeView)?.[1] || "Settings"}</span>
            <h1>{activeView === "overview" ? "Good morning, Admin" : navItems.find(([id]) => id === activeView)?.[1] || "Settings"}</h1>
          </div>
          <div className="top-actions">
            <label className="search"><Icon name="search" size={18}/><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search anything…"/></label>
            <button className="icon-button" title="Notifications"><Icon name="bell" size={19}/><i/></button>
            <button className="primary-button" onClick={() => setModal({ type: "add" })}><Icon name="plus" size={18}/>Add student</button>
          </div>
        </header>

        {error && <div className="error-banner"><span>{error}</span><button onClick={() => loadData(true)}>Try again</button></div>}

        {activeView === "overview" && (
          <div className="content">
            <section className="stats-grid">
              <StatCard label="Total students" value={totalStudents} icon="users" tone="violet" detail="+12% this semester"/>
              <StatCard label="Fees collected" value={money(collectedFees)} icon="wallet" tone="green" detail="Successful transactions"/>
              <StatCard label="Outstanding" value={money(outstandingFees)} icon="receipt" tone="orange" detail="Across active fee records"/>
              <StatCard label="Recent payments" value={recentPayments.length} icon="receipt" tone="blue" detail="Latest 5 transactions"/>
            </section>
            <section className="dashboard-grid">
              <div className="panel fee-summary">
                <PanelHeader title="Fee collection" action={<button className="text-button" onClick={() => setActiveView("fees")}>View report</button>}/>
                <div className="collection-chart">
                  <div className="collection-ring" style={{ "--progress": `${Math.min(100, collectedFees && (Number(collectedFees) / (Number(collectedFees) + Number(outstandingFees))) * 100) || 0}%` }}>
                    <div><strong>{collectedFees && Number(collectedFees) + Number(outstandingFees) ? Math.round((Number(collectedFees) / (Number(collectedFees) + Number(outstandingFees))) * 100) : 0}%</strong><span>Collected</span></div>
                  </div>
                  <div className="legend">
                    <div><i className="dot green-dot"/><span>Collected</span><strong>{money(collectedFees)}</strong></div>
                    <div><i className="dot orange-dot"/><span>Outstanding</span><strong>{money(outstandingFees)}</strong></div>
                  </div>
                </div>
              </div>
              <div className="panel recent-panel">
                <PanelHeader title="Recent payments" action={<button className="text-button" onClick={() => setActiveView("payments")}>View all</button>}/>
                <PaymentsList payments={recentPayments} money={money}/>
              </div>
            </section>
            <div className="panel">
              <PanelHeader title="Recent students" action={<button className="text-button" onClick={() => setActiveView("students")}>View all students</button>}/>
              <StudentsTable students={filteredStudents.slice(0, 6)} onEdit={(student) => setModal({ type: "edit", student })} onDelete={deleteStudent}/>
            </div>
          </div>
        )}

        {activeView === "students" && (
          <div className="content">
            <div className="section-toolbar">
              <div><h2>Student directory</h2><p>{students.length} registered students</p></div>
              <div className="toolbar-actions"><button className="secondary-button" onClick={exportCsv}><Icon name="download" size={17}/>Export</button><button className="secondary-button" onClick={() => loadData(true)}><Icon name="refresh" size={17}/>{refreshing ? "Refreshing" : "Refresh"}</button></div>
            </div>
            <div className="panel"><StudentsTable students={filteredStudents} onEdit={(student) => setModal({ type: "edit", student })} onDelete={deleteStudent}/></div>
          </div>
        )}

        {activeView === "fees" && (
          <div className="content">
            <div className="section-toolbar"><div><h2>Fee management</h2><p>Track balances and payment status</p></div><button className="secondary-button" onClick={() => loadData(true)}><Icon name="refresh" size={17}/>Refresh</button></div>
            <div className="panel"><FeesTable fees={filteredFees} money={money} onPay={(fee) => setModal({ type: "pay", fee })}/></div>
          </div>
        )}

        {activeView === "payments" && (
          <div className="content">
            <div className="section-toolbar"><div><h2>Payments</h2><p>Recent M-PESA and fee transactions</p></div></div>
            <div className="panel"><PaymentsTable payments={recentPayments} money={money}/></div>
          </div>
        )}

        {activeView === "settings" && (
          <div className="content"><div className="panel settings-panel"><h2>System settings</h2><p>University profile and M-PESA configuration are managed from the Django administration area.</p><a className="primary-link" href="http://127.0.0.1:8000/admin/" target="_blank" rel="noreferrer">Open Django Admin</a></div></div>
        )}
      </main>

      {modal && (
        <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && setModal(null)}>
          <div className="modal">
            {modal.type === "pay" ? (
              <>
                <div className="modal-header"><div><h2>Pay fee</h2><p>{modal.fee.student_name} - {modal.fee.registration_number}</p></div><button type="button" className="icon-button" onClick={() => setModal(null)}><Icon name="close" size={19}/></button></div>
                <form onSubmit={payFee}>
                  <div className="payment-summary"><div><span>Outstanding balance</span><strong>{money(modal.fee.outstanding_balance)}</strong></div></div>
                  <div className="form-grid">
                    <label>Phone number<input name="phone_number" type="tel" inputMode="tel" defaultValue="" placeholder="0712345678 or 254712345678" required/></label>
                    <label>Payment amount<input name="amount" type="number" min="1" step="0.01" max={modal.fee.outstanding_balance} defaultValue={modal.fee.outstanding_balance} required/></label>
                  </div>
                  {formError && <p className="form-error">{formError}</p>}
                  <div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setModal(null)}>Cancel</button><button type="submit" className="primary-button">Pay now</button></div>
                </form>
              </>
            ) : modal.type === "payment-status" ? (
              <>
                <div className="modal-header"><div><h2>M-PESA payment</h2><p>{modal.fee.student_name}</p></div><button type="button" className="icon-button" onClick={() => setModal(null)}><Icon name="close" size={19}/></button></div>
                <div className={`payment-status ${modal.status === "SUCCESS" ? "confirmed" : ""}`}>
                  {modal.status === "SUCCESS" ? (
                    <>
                      <div className="confirmation-icon" aria-label="Payment confirmed">✓</div>
                      <h3>Payment confirmed</h3>
                      <p>Your M-PESA payment was received and the student fee record has been updated.</p>
                      <div className="confirmation-details">
                        <div><span>Receipt number</span><strong>{modal.confirmation?.transaction_code || "-"}</strong></div>
                        <div><span>Amount paid</span><strong>{money(modal.confirmation?.amount)}</strong></div>
                        <div><span>Phone number</span><strong>{modal.confirmation?.phone_number || "-"}</strong></div>
                        <div><span>Outstanding balance</span><strong>{money(modal.confirmation?.outstanding_balance)}</strong></div>
                      </div>
                    </>
                  ) : (
                    <>
                      <div className={`status-badge ${modal.status === "FAILED" ? "unpaid" : "pending"}`}><i/> {modal.status}</div>
                      <p>{modal.status === "PENDING" ? "Enter your M-PESA PIN on the phone prompt. The payment status will confirm automatically." : "The payment failed or was cancelled. No fee balance was reduced."}</p>
                    </>
                  )}
                  <button type="button" className="primary-button" onClick={() => setModal(null)}>Done</button>
                </div>
              </>
            ) : (
            <div className="modal-header"><div><h2>{modal.type === "edit" ? "Edit student" : "Add new student"}</h2><p>Student record details</p></div><button className="icon-button" onClick={() => setModal(null)}><Icon name="close" size={19}/></button></div>
            )}
            {modal.type !== "pay" && modal.type !== "payment-status" && (
            <form onSubmit={saveStudent}>
              <div className="form-grid">
                <label>Registration number<input name="registration_number" defaultValue={modal.student?.registration_number} required/></label>
                <label>First name<input name="first_name" defaultValue={modal.student?.first_name} required/></label>
                <label>Last name<input name="last_name" defaultValue={modal.student?.last_name} required/></label>
                <label>Email address<input name="email" type="email" defaultValue={modal.student?.email} required/></label>
                <label>Phone number<input name="phone_number" defaultValue={modal.student?.phone_number} required/></label>
                <label>Course<input name="course" defaultValue={modal.student?.course} required/></label>
                <label>Year of study<select name="year_of_study" defaultValue={modal.student?.year_of_study || 1}>{[1,2,3,4,5,6].map((year) => <option key={year} value={year}>Year {year}</option>)}</select></label>
              </div>
              {formError && <p className="form-error">{formError}</p>}
              <div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setModal(null)}>Cancel</button><button type="submit" className="primary-button">{modal.type === "edit" ? "Save changes" : "Create student"}</button></div>
            </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value, icon, tone, detail }) {
  return <article className="stat-card"><div className={`stat-icon ${tone}`}><Icon name={icon} size={21}/></div><div className="stat-copy"><span>{label}</span><strong>{value}</strong><small>{detail}</small></div></article>;
}

function PanelHeader({ title, action }) {
  return <div className="panel-header"><h2>{title}</h2>{action}</div>;
}

function StudentsTable({ students, onEdit, onDelete }) {
  return <div className="table-wrap"><table><thead><tr><th>Student</th><th>Registration</th><th>Course</th><th>Year</th><th>Status</th><th aria-label="Actions"/></tr></thead><tbody>
    {students.map((student) => <tr key={student.id || student.registration_number}><td><div className="student-cell"><div className="student-avatar">{`${student.first_name?.[0] || ""}${student.last_name?.[0] || ""}`}</div><div><strong>{`${student.first_name || ""} ${student.last_name || ""}`.trim() || "-"}</strong><span>{student.email || "No email"}</span></div></div></td><td><code>{student.registration_number || "-"}</code></td><td>{student.course || "-"}</td><td><span className="year-badge">Year {student.year_of_study || "-"}</span></td><td><span className="status-badge success"><i/>Active</span></td><td><div className="row-actions"><button onClick={() => onEdit(student)}>Edit</button><button className="danger" onClick={() => onDelete(student)}>Delete</button></div></td></tr>)}
    {students.length === 0 && <tr><td colSpan="6"><div className="empty-state">No student records found.</div></td></tr>}
  </tbody></table></div>;
}

function FeesTable({ fees, money, onPay }) {
  return <div className="table-wrap"><table><thead><tr><th>Student</th><th>Academic year</th><th>Semester</th><th>Total fees</th><th>Paid</th><th>Balance</th><th>Status</th><th>Action</th></tr></thead><tbody>
    {fees.map((fee, index) => { const status = String(fee.status || "").toLowerCase(); const balance = Number(fee.outstanding_balance ?? fee.balance ?? 0); return <tr key={fee.id || fee.registration_number || index}><td><strong>{fee.student_name || "-"}</strong></td><td>{fee.academic_year || "-"}</td><td>{fee.semester || "-"}</td><td>{money(fee.total_fees ?? fee.amount_due)}</td><td>{money(fee.amount_paid)}</td><td><strong>{money(balance)}</strong></td><td><span className={`status-badge ${status.includes("success") || status.includes("paid") ? "success" : status.includes("pending") ? "pending" : "unpaid"}`}><i/>{fee.status || "Unpaid"}</span></td><td>{balance > 0 ? <button type="button" className="pay-button" onClick={() => onPay(fee)}>Pay now</button> : <span className="status-badge success"><i/>Paid</span>}</td></tr>; })}
    {fees.length === 0 && <tr><td colSpan="8"><div className="empty-state">No fee records found.</div></td></tr>}
  </tbody></table></div>;
}

function PaymentsList({ payments, money }) {
  if (!payments.length) return <div className="empty-state compact">No recent payments.</div>;
  return <div className="payment-list">{payments.slice(0, 5).map((payment) => <div className="payment-row" key={payment.id}><div className="payment-avatar">{payment.student_name?.split(" ").map((part) => part[0]).slice(0, 2).join("")}</div><div className="payment-info"><strong>{payment.student_name}</strong><span>{new Date(payment.created_at).toLocaleDateString("en-KE", { day: "numeric", month: "short", year: "numeric" })}</span></div><div className="payment-amount"><strong>{money(payment.amount)}</strong><span className={String(payment.status).toLowerCase() === "success" ? "success-text" : ""}>{payment.status}</span></div></div>)}</div>;
}

function PaymentsTable({ payments, money }) {
  return <div className="table-wrap"><table><thead><tr><th>Student</th><th>Amount</th><th>Status</th><th>Date</th><th>Reference</th></tr></thead><tbody>
    {payments.map((payment) => <tr key={payment.id}><td><strong>{payment.student_name}</strong></td><td><strong>{money(payment.amount)}</strong></td><td><span className={`status-badge ${String(payment.status).toLowerCase() === "success" ? "success" : String(payment.status).toLowerCase() === "pending" ? "pending" : "unpaid"}`}><i/>{payment.status}</span></td><td>{new Date(payment.created_at).toLocaleString("en-KE")}</td><td><code>{payment.transaction_code || payment.id}</code></td></tr>)}
    {payments.length === 0 && <tr><td colSpan="5"><div className="empty-state">No payments found.</div></td></tr>}
  </tbody></table></div>;
}

export default App;
