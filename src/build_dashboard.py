from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "output"
DATA_FILE = OUTPUT / "dashboard_data.json"
HTML_FILE = OUTPUT / "dashboard.html"

TEMPLATE = r"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>LABC Copilot Readiness Dashboard</title>
  <link rel="stylesheet" href="style.css" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/chartjs-plugin-datalabels@2"></script>
</head>
<body>
  <header>
    <h1>LABC Copilot Readiness Dashboard</h1>
    <p>Risk view for Microsoft 365 Copilot go-live based on content scan, labels, sharing exposure, and PII detections.</p>
  </header>

  <main>
    <section class="kpi-grid" id="kpiGrid"></section>

    <section class="chart-grid">
      <div class="card chart-card sensitivity-card">
        <div class="card-heading">
          <h2>Label Distribution</h2>
          <p>Current site labels by confidentiality level.</p>
        </div>
        <div class="chart-box doughnut-box">
          <canvas id="labelChart"></canvas>
        </div>
      </div>

      <div class="card chart-card risk-card">
        <div class="card-heading">
          <h2>Risk Distribution</h2>
          <p>Site risk levels based on PII, sharing exposure, and label readiness.</p>
        </div>
        <div class="chart-box doughnut-box">
          <canvas id="riskChart"></canvas>
        </div>
      </div>
    </section>
    <section class="card remediation-card">
      <div class="card-heading">
        <h2>Recommended Remediation Actions</h2>
        <p>Priority actions based on label gaps, external exposure, anonymous links, Copilot reach, and PII presence.</p>
      </div>
      <div class="chart-box-wide">
        <canvas id="remediationActionChart"></canvas>
      </div>
    </section>

    <section class="card table-card">
      <h2>Top Risk Sites</h2>
      <table>
        <thead>
          <tr>
            <th>Site</th>
            <th>Owner</th>
            <th>Current Label</th>
            <th>Recommended</th>
            <th>PII Matches</th>
            <th>Anonymous Links</th>
            <th>External Guests</th>
            <th>Copilot Reachable</th>
            <th>Risk</th>
          </tr>
        </thead>
        <tbody id="riskTable"></tbody>
      </table>
    </section>
    <section class="card findings-card">
      <h2>Data Quality Findings</h2>

      <ul class="findings-list">
        <li>Removed 1 summary (TOTAL) row from site inventory.</li>
        <li>Normalized mixed date formats.</li>
        <li>Standardized legacy sensitivity labels.</li>
        <li>Flagged 2 orphan PII records not found in the site inventory.</li>
        <li>Converted invalid PII match counts to numeric and flagged invalid values.</li>
        <li>Verified Copilot eligibility instead of assuming all users were eligible.</li>
      </ul>
    </section>
    <section class="card methodology-card">
      <h2>Risk Scoring Methodology</h2>
    <div class="methodology-grid">
      <div><span class="badge Critical">Critical</span><p>Risk score 11+. Usually sensitive data combined with exposure, weak labeling, or Copilot reachability.</p></div>
      <div><span class="badge High">High</span><p>Risk score 7–10. Sensitive or restricted content with governance or sharing concerns.</p></div>
      <div><span class="badge Medium">Medium</span><p>Risk score 4–6. Moderate sensitivity, PII, unlabelled status, or limited exposure indicators.</p></div>
      <div><span class="badge Low">Low</span><p>Risk score 0–3. No major sensitivity, exposure, or Copilot readiness concerns.</p></div>
    </div>
  </section>
  </main>

  <footer>
    <p>Prepared for LABC Senior Data Strategist assessment.</p>
  </footer>

  <script>
    const dashboardData = __DASHBOARD_DATA__;

    const labelColors = {
      Public: "#22c55e",
      Internal: "#3b82f6",
      Confidential: "#f59e0b",
      Restricted: "#dc2626",
      Unlabelled: "#9ca3af"
    };

    const riskColors = {
      Low: "#22c55e",
      Medium: "#facc15",
      High: "#f97316",
      Critical: "#dc2626"
    };

    const actionColors = {
      Critical: "#dc2626",
      High: "#f97316",
      Medium: "#facc15",
      Low: "#22c55e"
    };

    const centerTextPlugin = {
      id: "centerTextPlugin",
      afterDraw(chart) {
        const centerText = chart.options.plugins.centerText;
        if (!centerText) return;

        const {ctx, chartArea: {left, right, top, bottom}} = chart;
        const x = (left + right) / 2;
        const y = (top + bottom) / 2;

        ctx.save();
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";

        ctx.fillStyle = "#111827";
        ctx.font = "700 30px Arial";
        ctx.fillText(centerText.value, x, y - 8);

        ctx.fillStyle = "#6b7280";
        ctx.font = "600 12px Arial";
        ctx.fillText(centerText.label, x, y + 18);

        ctx.restore();
      }
    };

    Chart.register(ChartDataLabels, centerTextPlugin);

    function renderKpis(kpis) {
      const kpiGrid = document.getElementById("kpiGrid");

      const cards = [
        ["Total Sites", kpis.total_sites, "kpi-neutral"],
        ["Unlabelled Sites", kpis.unlabelled_sites, "kpi-yellow"],
        ["Sites with PII", kpis.sites_with_pii, "kpi-orange"],
        ["Anonymous Link Sites", kpis.sites_with_anonymous_links, "kpi-orange"],
        ["Critical / High Risk", kpis.critical_or_high_risk_sites, "kpi-red"],
        ["Copilot Reachable Sensitive Sites", kpis.copilot_reachable_sensitive_sites, "kpi-red"],
        ["Copilot Eligible Users", `${kpis.copilot_eligible_users_in_sample} / ${kpis.total_license_rows}`, "kpi-orange"],
        ["License Rows", kpis.total_license_rows, "kpi-neutral"],
      ];

      kpiGrid.innerHTML = cards.map(([label, value, className]) => `
        <div class="kpi-card ${className}">
          <h3>${label}</h3>
          <div class="value">${value}</div>
        </div>
      `).join("");
    }

    function renderDoughnutChart(canvasId, values, colorMap, centerLabel) {
      const labels = Object.keys(values);
      const data = Object.values(values);
      const total = data.reduce((sum, value) => sum + value, 0);
      const colors = labels.map(label => colorMap[label] ?? "#9ca3af");

      new Chart(document.getElementById(canvasId), {
        type: "doughnut",
        data: {
          labels: labels,
          datasets: [{
            data: data,
            backgroundColor: colors,
            borderColor: "#ffffff",
            borderWidth: 3,
            hoverOffset: 8
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "62%",
          layout: { padding: 8 },
          plugins: {
            centerText: {
              value: total,
              label: centerLabel
            },
            legend: {
              position: "bottom",
              labels: {
                usePointStyle: true,
                pointStyle: "circle",
                padding: 16,
                generateLabels(chart) {
                  const dataset = chart.data.datasets[0];
                  return chart.data.labels.map((label, index) => {
                    const value = dataset.data[index];
                    const percentage = total ? Math.round(value / total * 100) : 0;
                    return {
                      text: `${label}: ${value} (${percentage}%)`,
                      fillStyle: dataset.backgroundColor[index],
                      strokeStyle: dataset.backgroundColor[index],
                      lineWidth: 0,
                      hidden: !chart.getDataVisibility(index),
                      index: index
                    };
                  });
                }
              }
            },
            tooltip: {
              callbacks: {
                label(context) {
                  const value = context.parsed;
                  const percentage = total ? Math.round(value / total * 100) : 0;
                  return `${context.label}: ${value} sites (${percentage}%)`;
                }
              }
            },
            datalabels: {
              color: "#ffffff",
              font: { weight: "bold", size: 14 },
              textStrokeColor: "rgba(0,0,0,0.25)",
              textStrokeWidth: 2,
              formatter(value) { return value; }
            }
          }
        }
      });
    }

    function renderRemediationActionChart(rows) {
      const labels = rows.map(row => row.action);
      const values = rows.map(row => row.site_count);
      const colors = rows.map(row => actionColors[row.priority] ?? "#2563eb");

      new Chart(document.getElementById("remediationActionChart"), {
        type: "bar",
        data: {
          labels: labels,
          datasets: [{
            label: "Sites",
            data: values,
            backgroundColor: colors,
            borderRadius: 8,
            borderSkipped: false
          }]
        },
        options: {
          indexAxis: "y",
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label(context) {
                  const row = rows[context.dataIndex];
                  return `${context.parsed.x} site(s): ${row.description}`;
                }
              }
            },
            datalabels: {
              anchor: "end",
              align: "right",
              color: "#111827",
              font: { weight: "bold" },
              formatter(value) { return value; }
            }
          },
          scales: {
            x: {
              beginAtZero: true,
              ticks: { precision: 0 },
              title: { display: true, text: "Number of sites" }
            },
            y: { ticks: { autoSkip: false } }
          }
        }
      });
    }

    function renderRiskTable(rows) {
      const table = document.getElementById("riskTable");

      table.innerHTML = rows.map(row => `
        <tr>
          <td>${row.site_id}<br><strong>${row.site_name ?? ""}</strong></td>
          <td>${row.owner ?? ""}</td>
          <td>${row.normalized_label}</td>
          <td>${row.recommended_label}</td>
          <td>${row.total_pii_matches}</td>
          <td>${row.anonymous_link_count}</td>
          <td>${row.external_guests_clean}</td>
          <td>${row.copilot_reachable ? "Yes" : "No"}</td>
          <td><span class="badge ${row.risk_level}">${row.risk_level}</span></td>
        </tr>
      `).join("");
    }

    renderKpis(dashboardData.kpis);
    renderDoughnutChart("labelChart", dashboardData.label_distribution, labelColors, "Sites");
    renderDoughnutChart("riskChart", dashboardData.risk_distribution, riskColors, "Sites");
    renderRiskTable(dashboardData.top_risk_sites ?? []);
    renderRemediationActionChart(dashboardData.remediation_actions ?? []);
  </script>
</body>
</html>
"""

def main():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        dashboard_data = json.load(f)

    html = TEMPLATE.replace("__DASHBOARD_DATA__", json.dumps(dashboard_data, indent=2))

    with open(HTML_FILE, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Dashboard written to: {HTML_FILE}")


if __name__ == "__main__":
    main()