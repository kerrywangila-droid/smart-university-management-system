import { useEffect, useState } from "react";
import API from "./api/api";
import "./App.css";

function App() {
  const [students, setStudents] = useState([]);
  const [fees, setFees] = useState([]);
  const [dashboard, setDashboard] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadData() {
      try {
        const [studentsResponse, dashboardResponse, feesResponse] =
          await Promise.all([
            API.get("/students/"),
            API.get("/students/dashboard/api/"),
            API.get("/students/fees/api/"),
          ]);

        const studentData = studentsResponse.data;
        const feeData = feesResponse.data;

        setStudents(
          Array.isArray(studentData)
            ? studentData
            : studentData.results || [],
        );
        setDashboard(dashboardResponse.data || {});
        setFees(Array.isArray(feeData) ? feeData : feeData.results || []);
        setError("");
      } catch (err) {
        console.error("Dashboard error:", err);
        setError(
          "Unable to load dashboard records. Check that Django is running.",
        );
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, []);

  const money = (value) =>
    `KES ${Number(value || 0).toLocaleString("en-KE", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;

  const totalPaid = fees.reduce(
    (sum, fee) => sum + Number(fee.amount_paid || 0),
    0,
  );
  const totalBalance = fees.reduce(
    (sum, fee) =>
      sum +
      Number(
        fee.outstanding_balance ??
          fee.balance ??
          Number(fee.total_fees || fee.amount_due || 0) -
            Number(fee.amount_paid || 0),
      ),
    0,
  );
  const totalStudents = dashboard.total_students ?? students.length;
  const collectedFees =
    dashboard.total_paid ??
    dashboard.total_fees_collected ??
    totalPaid;
  const outstandingFees =
    dashboard.outstanding_fees ??
    totalBalance;
  const recentPayments = Array.isArray(dashboard.recent_payments)
    ? dashboard.recent_payments.length
    : dashboard.recent_payments ?? dashboard.total_payments ?? 0;

  if (loading) {
    return (
      <div className="app">
        <h2>Loading dashboard...</h2>
      </div>
    );
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Smart University Management System</h1>
        <p>Student and Fee Payment Dashboard</p>
      </header>

      {error && <p className="error">{error}</p>}

      <h2>Dashboard Overview</h2>
      <div className="cards">
        <div className="card">
          <h3>Total Students</h3>
          <p>{totalStudents}</p>
        </div>
        <div className="card">
          <h3>Total Fees Collected</h3>
          <p>{money(collectedFees)}</p>
        </div>
        <div className="card">
          <h3>Outstanding Fees</h3>
          <p>{money(outstandingFees)}</p>
        </div>
        <div className="card">
          <h3>Recent Payments</h3>
          <p>{recentPayments}</p>
        </div>
      </div>

      <h2>Student Records</h2>
      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Registration Number</th>
              <th>Student Name</th>
              <th>Course</th>
              <th>Year of Study</th>
            </tr>
          </thead>
          <tbody>
            {students.map((student, index) => (
              <tr key={student.id || student.registration_number || index}>
                <td>{student.registration_number || "-"}</td>
                <td>{`${student.first_name || ""} ${student.last_name || ""}`.trim() || "-"}</td>
                <td>{student.course || "-"}</td>
                <td>{student.year_of_study || "-"}</td>
              </tr>
            ))}
            {students.length === 0 && (
              <tr>
                <td colSpan="4">No student records found.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <h2>Student Fee Management</h2>
      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Student Name</th>
              <th>Academic Year</th>
              <th>Semester</th>
              <th>Total Fees</th>
              <th>Amount Paid</th>
              <th>Outstanding Balance</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {fees.map((fee, index) => (
              <tr key={fee.id || fee.registration_number || index}>
                <td>{fee.student_name || "-"}</td>
                <td>{fee.academic_year || "-"}</td>
                <td>{fee.semester || "-"}</td>
                <td>{money(fee.total_fees ?? fee.amount_due)}</td>
                <td>{money(fee.amount_paid)}</td>
                <td>{money(fee.outstanding_balance ?? fee.balance)}</td>
                <td>{fee.status || "-"}</td>
              </tr>
            ))}
            {fees.length === 0 && (
              <tr>
                <td colSpan="7">No fee records found.</td>
              </tr>
            )}
          </tbody>
          {fees.length > 0 && (
            <tfoot>
              <tr>
                <th colSpan="3">Total</th>
                <th>{money(fees.reduce((sum, fee) => sum + Number(fee.total_fees ?? fee.amount_due ?? 0), 0))}</th>
                <th>{money(totalPaid)}</th>
                <th>{money(totalBalance)}</th>
                <th>-</th>
              </tr>
            </tfoot>
          )}
        </table>
      </div>
    </div>
  );
}

export default App;
