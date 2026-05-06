import pandas as pd
import json
import os
import glob
from config.config_loader import config

def load_data():
    # Load pipeline runs
    csv_file = config['monitoring'].get('csv_log_file', 'pipeline_runs.csv')
    if os.path.exists(csv_file):
        runs_df = pd.read_csv(csv_file)
        runs_data = runs_df.to_dict(orient='records')
    else:
        runs_data = []

    # Get the latest error files to summarize
    error_summary = {}
    error_dir = "data/errors"
    if os.path.exists(error_dir):
        error_files = glob.glob(os.path.join(error_dir, "*.csv"))
        if error_files:
            latest_file = max(error_files, key=os.path.getctime)
            try:
                err_df = pd.read_csv(latest_file)
                if 'error_reason' in err_df.columns:
                    reasons = err_df['error_reason'].value_counts().to_dict()
                    error_summary = {
                        "file": os.path.basename(latest_file),
                        "total_errors": len(err_df),
                        "reasons": reasons
                    }
            except Exception as e:
                pass
                
    # Calculate Pipeline Health Score (US-024)
    health_score = 100
    if runs_data:
        total_runs = len(runs_data)
        failed_runs = len([r for r in runs_data if r.get('status') == 'FAILED'])
        health_score = max(0, int(100 - ((failed_runs / total_runs) * 100)))
                
    return runs_data, error_summary, health_score

def generate_html(runs_data, error_summary, health_score):
    runs_json = json.dumps(runs_data)
    error_json = json.dumps(error_summary)
    health_score_json = json.dumps(health_score)
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Pipeline Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-dark: #0f172a;
            --bg-card: rgba(30, 41, 59, 0.7);
            --primary: #3b82f6;
            --primary-glow: rgba(59, 130, 246, 0.5);
            --success: #10b981;
            --danger: #ef4444;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
        }}
        
        * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: 'Outfit', sans-serif; }}
        
        body {{
            background-color: var(--bg-dark);
            color: var(--text-main);
            min-height: 100vh;
            background-image: 
                radial-gradient(circle at 15% 50%, rgba(59, 130, 246, 0.15), transparent 25%),
                radial-gradient(circle at 85% 30%, rgba(16, 185, 129, 0.15), transparent 25%);
        }}

        .container {{ max-width: 1200px; margin: 0 auto; padding: 40px 20px; }}
        
        header {{
            text-align: center;
            margin-bottom: 50px;
        }}
        
        h1 {{
            font-size: 3rem;
            font-weight: 600;
            background: linear-gradient(to right, #60a5fa, #34d399);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }}
        
        .grid {{
            display: grid;
            grid-template-columns: 1fr;
            gap: 30px;
        }}
        
        @media (min-width: 768px) {{
            .grid {{ grid-template-columns: 1fr 2fr; }}
        }}
        
        .card {{
            background: var(--bg-card);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 20px;
            padding: 30px;
            box-shadow: 0 4px 30px rgba(0, 0, 0, 0.1);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }}
        
        .card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
            border: 1px solid rgba(255, 255, 255, 0.2);
        }}
        
        h2 {{ font-size: 1.5rem; margin-bottom: 20px; color: var(--text-main); border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 10px; }}
        
        table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
        th, td {{ padding: 15px 10px; text-align: left; border-bottom: 1px solid rgba(255,255,255,0.05); }}
        th {{ color: var(--text-muted); font-weight: 400; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 1px; }}
        tr:last-child td {{ border-bottom: none; }}
        
        .badge {{
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 600;
        }}
        
        .status-SUCCESS {{ background-color: rgba(16, 185, 129, 0.2); color: var(--success); border: 1px solid rgba(16, 185, 129, 0.5); }}
        .status-FAILED {{ background-color: rgba(239, 68, 68, 0.2); color: var(--danger); border: 1px solid rgba(239, 68, 68, 0.5); }}
        
        .error-breakdown {{ margin-top: 20px; }}
        .error-item {{ display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid rgba(255,255,255,0.05); }}
        .error-reason {{ color: var(--text-muted); }}
        .error-count {{ font-weight: 600; color: var(--danger); }}
        
        .stat-box {{ text-align: center; margin: 20px 0; }}
        .stat-value {{ font-size: 3rem; font-weight: 600; color: var(--primary); text-shadow: 0 0 20px var(--primary-glow); }}
        .stat-label {{ color: var(--text-muted); font-size: 0.9rem; text-transform: uppercase; letter-spacing: 1px; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Data Pipeline Dashboard</h1>
            <p style="color: var(--text-muted);">Real-time overview of ingestion, validation, and error tracking.</p>
            <div style="margin-top: 20px; font-size: 1.5rem;">
                Pipeline Health Score: <span id="health-score" style="font-weight: 600; color: var(--success);">{health_score}%</span>
            </div>
        </header>
        
        <div class="grid">
            <div class="card">
                <h2>Latest Error Summary</h2>
                <div id="error-content">
                    <!-- Injected via JS -->
                </div>
            </div>
            
            <div class="card">
                <h2>Recent Pipeline Runs</h2>
                <div style="overflow-x: auto;">
                    <table>
                        <thead>
                            <tr>
                                <th>File Name</th>
                                <th>Status</th>
                                <th>Clean Rows</th>
                                <th>Duration</th>
                                <th>Date</th>
                            </tr>
                        </thead>
                        <tbody id="runs-table-body">
                            <!-- Injected via JS -->
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>

    <script>
        const runsData = {runs_json};
        const errorData = {error_json};
        
        // Render Error Summary
        const errorContainer = document.getElementById('error-content');
        if (Object.keys(errorData).length > 0) {{
            let html = `
                <div class="stat-box">
                    <div class="stat-value">${{errorData.total_errors}}</div>
                    <div class="stat-label">Total Errors Found</div>
                </div>
                <p style="text-align: center; color: var(--text-muted); font-size: 0.85rem; margin-bottom: 20px;">File: ${{errorData.file}}</p>
                <div class="error-breakdown">
            `;
            
            for (const [reason, count] of Object.entries(errorData.reasons)) {{
                html += `
                    <div class="error-item">
                        <span class="error-reason">${{reason}}</span>
                        <span class="error-count">${{count}}</span>
                    </div>
                `;
            }}
            html += `</div>`;
            errorContainer.innerHTML = html;
        }} else {{
            errorContainer.innerHTML = `<p style="color: var(--text-muted); text-align: center; padding: 30px;">No error data available yet.</p>`;
        }}

        // Render Runs Table
        const tableBody = document.getElementById('runs-table-body');
        if (runsData.length > 0) {{
            // Sort by start_time descending
            runsData.sort((a, b) => new Date(b.start_time) - new Date(a.start_time));
            
            // Take top 10
            const recentRuns = runsData.slice(0, 10);
            
            let html = '';
            recentRuns.forEach(run => {{
                const date = new Date(run.start_time);
                const dateStr = date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], {{hour: '2-digit', minute:'2-digit'}});
                const duration = parseFloat(run.duration_seconds || 0).toFixed(2) + 's';
                const rows = run.records_processed || 0;
                
                html += `
                    <tr>
                        <td style="font-weight: 600;">${{run.file_name}}</td>
                        <td><span class="badge status-${{run.status}}">${{run.status}}</span></td>
                        <td>${{rows}}</td>
                        <td>${{duration}}</td>
                        <td style="color: var(--text-muted); font-size: 0.9rem;">${{dateStr}}</td>
                    </tr>
                `;
            }});
            tableBody.innerHTML = html;
        }} else {{
            tableBody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted);">No pipeline runs recorded yet.</td></tr>`;
        }}
    </script>
</body>
</html>"""
    
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    dashboard_path = os.path.join(BASE_DIR, 'dashboard.html')
    with open(dashboard_path, 'w', encoding='utf-8') as f:
        f.write(html)
        
    print(f"Dashboard successfully generated at: {dashboard_path}")

if __name__ == "__main__":
    runs, errors, h_score = load_data()
    generate_html(runs, errors, h_score)
