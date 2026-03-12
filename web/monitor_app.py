from flask import Flask, render_template_string, jsonify, request, send_from_directory
import json
import os
import time
import subprocess
import sys
import threading
import glob
import pandas as pd

app = Flask(__name__)

# Paths relative to web/ folder
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
SRC_DIR = os.path.join(BASE_DIR, 'src')
LOGS_DIR = os.path.join(BASE_DIR, 'logs')

DATA_FILE = os.path.join(DATA_DIR, "monitor_data.json")
STOP_FILE = os.path.join(DATA_DIR, "stop_signal.txt")
START_FILE = os.path.join(DATA_DIR, "start_signal.txt")
LOG_FILE = os.path.join(DATA_DIR, "training_log.txt")
TRAIN_SCRIPT = os.path.join(SRC_DIR, "train_mario.py")

# HTML Template using the "Dark Transparent" style - Compact Version
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mario AI Monitor</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {
            margin: 0;
            padding: 0;
            height: 100vh;
            width: 100vw;
            background-color: #050505; /* Darker background for Tron feel */
            background-image: url('/background.png');
            background-size: cover;
            background-position: center left; 
            background-repeat: no-repeat;
            font-family: 'Segoe UI', sans-serif;
            color: white;
            overflow: hidden;
        }

        .view-container {
            position: relative;
            width: 100%;
            height: 100%;
            overflow: hidden;
            padding: 20px;
            box-sizing: border-box;
            display: flex;
            justify-content: flex-end; /* Align to the RIGHT */
            align-items: center;
        }

        #dashboard-view {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            /* Rows: Stats (Auto), Graph (Flexible/Big), Log/Controls (Fixed taller) */
            grid-template-rows: auto 1fr 220px; 
            gap: 15px;
            width: 60%; /* Strictly 60% width */
            max-width: 1000px;
            height: 95%; /* Fill most of the screen height */
            margin-right: 40px; /* Spacing from right edge */
        }

        .widget {
            background: rgba(0, 0, 0, 0.75);
            backdrop-filter: blur(15px);
            border-radius: 12px;
            padding: 15px;
            border: 1px solid rgba(0, 243, 255, 0.2); /* Subtle Cyan border */
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.6);
            display: flex;
            flex-direction: column;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
            overflow: hidden;
            position: relative;
        }

        .widget:hover {
            transform: translateY(-2px);
            box-shadow: 0 0 15px rgba(0, 243, 255, 0.15); /* Cyan glow on hover */
            border-color: rgba(0, 243, 255, 0.5);
        }

        .widget h2 {
            margin-top: 0;
            font-size: 0.9em;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            padding-bottom: 8px;
            margin-bottom: 10px;
            font-weight: 600;
            letter-spacing: 1px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            color: #00f3ff; /* Tron Cyan Text */
            text-transform: uppercase;
            text-shadow: 0 0 5px rgba(0, 243, 255, 0.5);
        }

        .live-indicator {
            width: 8px;
            height: 8px;
            background-color: #555;
            border-radius: 50%;
            box-shadow: none;
            transition: all 0.3s;
        }
        
        .live-indicator.active {
            background-color: #00f3ff;
            box-shadow: 0 0 8px rgba(0, 243, 255, 0.8);
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(0, 243, 255, 0.7); }
            70% { transform: scale(1); box-shadow: 0 0 0 6px rgba(0, 243, 255, 0); }
            100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(0, 243, 255, 0); }
        }

        /* Stat Styling */
        .stat-big {
            font-size: 2.2em;
            font-weight: bold;
            text-align: center;
            margin: auto 0;
            text-shadow: 0 0 10px rgba(0, 243, 255, 0.3);
            color: #fff;
        }
        
        .stat-label {
            text-align: center;
            font-size: 0.85em;
            opacity: 0.8;
            margin-bottom: auto;
            color: #ccc;
        }

        .stat-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 0;
            border-bottom: 1px solid rgba(255,255,255,0.05);
            font-size: 0.9em;
        }

        /* Control Buttons */
        .btn-container {
            display: flex;
            flex-direction: row; /* Side by side */
            gap: 15px;
            margin-top: auto;
            margin-bottom: auto;
            justify-content: center;
        }

        .control-btn {
            width: 100%;
            padding: 12px; 
            font-size: 0.9em; 
            font-weight: bold;
            border-radius: 6px; 
            cursor: pointer;
            transition: all 0.2s;
            text-transform: uppercase;
            text-align: center;
            border: 1px solid transparent;
            letter-spacing: 1px;
        }

        .start-btn {
            background: rgba(0, 243, 255, 0.15);
            color: #00f3ff;
            border-color: #00f3ff;
        }

        .start-btn:hover {
            background: rgba(0, 243, 255, 0.3);
            color: white;
            box-shadow: 0 0 15px rgba(0, 243, 255, 0.4);
        }

        .stop-btn {
            background: rgba(255, 159, 0, 0.15); /* Orange */
            color: #ff9f00;
            border-color: #ff9f00;
        }

        .stop-btn:hover {
            background: rgba(255, 159, 0, 0.3);
            color: white;
            box-shadow: 0 0 15px rgba(255, 159, 0, 0.4);
        }
        
        #status-msg {
            text-align: center;
            margin-top: 10px;
            font-weight: bold;
            color: #ddd;
            font-size: 0.8em;
            min-height: 1.2em;
            text-transform: uppercase;
            letter-spacing: 1px;
        }

        /* Log/Console Widget */
        .log-container {
            flex-grow: 1;
            overflow-y: auto;
            font-family: 'Consolas', monospace;
            font-size: 0.8em;
            background: rgba(0,0,0,0.4);
            padding: 10px;
            border-radius: 6px;
            color: #00f3ff; /* Matrix/Tron text color */
            white-space: pre-wrap;
            border: 1px solid rgba(0, 243, 255, 0.1);
        }
        
        /* Scrollbar */
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: rgba(0, 0, 0, 0.3); }
        ::-webkit-scrollbar-thumb { background: rgba(0, 243, 255, 0.3); border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: rgba(0, 243, 255, 0.6); }

        /* Tooltip Styling */
        #tooltip {
            position: absolute;
            background: rgba(0, 0, 0, 0.9);
            border: 1px solid #00f3ff;
            color: #fff;
            padding: 10px;
            border-radius: 4px;
            font-size: 0.8em;
            max-width: 250px;
            pointer-events: none;
            opacity: 0;
            transition: opacity 0.2s;
            z-index: 1000;
            box-shadow: 0 0 10px rgba(0, 243, 255, 0.3);
        }
    </style>
    <script>
        let rewardChart;

        function updateStats() {
            fetch('/data')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('timesteps').innerText = data.timesteps.toLocaleString();
                    document.getElementById('episodes').innerText = data.episodes.toLocaleString();
                    document.getElementById('game_scores_best').innerText = data.best_reward.toFixed(2);
                    document.getElementById('game_scores_last').innerText = data.last_reward.toFixed(2);
                    
                    // Update Status
                    const statusEl = document.getElementById('training-status');
                    const indicator = document.getElementById('live-indicator');
                    const controlStatusEl = document.getElementById('status-msg');
                    
                    if (data.status === "TRAINING") {
                        statusEl.innerText = "RUNNING";
                        statusEl.style.color = "#00f3ff";
                        indicator.classList.add('active');
                        
                        controlStatusEl.innerText = "SYSTEM ACTIVE";
                        controlStatusEl.style.color = "#00f3ff";
                    } else if (data.status === "STARTING") {
                        statusEl.innerText = "STARTING";
                        statusEl.style.color = "#ff9f00";
                        indicator.classList.add('active');
                        
                        controlStatusEl.innerText = "INITIALIZING...";
                        controlStatusEl.style.color = "#ff9f00";
                    } else {
                        statusEl.innerText = data.status || "IDLE";
                        statusEl.style.color = "#ff5555";
                        indicator.classList.remove('active');
                        
                        controlStatusEl.innerText = "SYSTEM IDLE";
                        controlStatusEl.style.color = "#ff5555";
                    }

                    // Update Log
                    if (data.logs) {
                        const logContainer = document.getElementById('log-container');
                        logContainer.innerHTML = data.logs.join('<br>');
                        logContainer.scrollTop = logContainer.scrollHeight; // Auto-scroll to bottom
                    }

                    // Update Chart
                    if (data.chart_data) {
                        updateChart(data.chart_data);
                    }

                    // Update Average Scores
                    const avgScoresContainer = document.getElementById('average-scores-container');
                    avgScoresContainer.innerHTML = ''; // Clear previous averages
                    if (data.average_scores && Object.keys(data.average_scores).length > 0) {
                        for (const version in data.average_scores) {
                            const avg = data.average_scores[version];
                            const row = document.createElement('div');
                            row.className = 'stat-row';
                            row.innerHTML = `<span>${version}</span><span style="font-weight:bold; color:#00f3ff;">${avg.toFixed(2)}</span>`;
                            avgScoresContainer.appendChild(row);
                        }
                    } else {
                        avgScoresContainer.innerHTML = '<div class="stat-row"><span>No Averages Yet</span></div>';
                    }
                })
                .catch(err => console.error('Error fetching data:', err));
        }

        function startTraining() {
            fetch('/start', { method: 'POST' })
                .then(response => response.json())
                .then(data => {
                    document.getElementById('status-msg').innerText = "STARTING...";
                });
        }

        function stopTraining() {
            fetch('/stop', { method: 'POST' })
                .then(response => response.json())
                .then(data => {
                    document.getElementById('status-msg').innerText = "STOPPING...";
                });
        }

        function initChart() {
            const ctx = document.getElementById('rewardChart').getContext('2d');
            rewardChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: []
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    animation: false,
                    scales: {
                        x: {
                            ticks: { color: '#888' },
                            grid: { color: 'rgba(255, 255, 255, 0.05)' },
                            title: { display: true, text: 'Episode', color: '#555' }
                        },
                        y: {
                            ticks: { color: '#888' },
                            grid: { color: 'rgba(255, 255, 255, 0.05)' },
                            title: { display: true, text: 'Reward', color: '#555' }
                        }
                    },
                    plugins: {
                        legend: {
                            labels: { color: '#ccc', font: { family: 'Segoe UI' } }
                        },
                        tooltip: {
                            mode: 'index',
                            intersect: false,
                            backgroundColor: 'rgba(0, 0, 0, 0.8)',
                            titleColor: '#00f3ff',
                            bodyColor: '#fff',
                            borderColor: '#00f3ff',
                            borderWidth: 1
                        }
                    }
                }
            });
        }

        function updateChart(chartData) {
            if (!rewardChart) {
                initChart();
            }
            
            // Calculate Moving Average for Smoothing
            const windowSize = 10; // Smooth over 10 episodes
            
            chartData.datasets.forEach(dataset => {
                const data = dataset.data.map(p => p.y);
                const smoothedData = [];
                
                for (let i = 0; i < data.length; i++) {
                    const start = Math.max(0, i - windowSize + 1);
                    const subset = data.slice(start, i + 1);
                    const avg = subset.reduce((a, b) => a + b, 0) / subset.length;
                    smoothedData.push({x: dataset.data[i].x, y: avg});
                }
                
                // Replace raw data with smoothed data
                dataset.data = smoothedData;
                dataset.pointRadius = 0; // Hide dots for cleaner line
                dataset.borderWidth = 2;
            });

            let currentTotalPoints = 0;
            rewardChart.data.datasets.forEach(ds => currentTotalPoints += ds.data.length);
            
            let newTotalPoints = 0;
            chartData.datasets.forEach(ds => newTotalPoints += ds.data.length);

            if (currentTotalPoints !== newTotalPoints) {
                rewardChart.data.labels = chartData.labels;
                rewardChart.data.datasets = chartData.datasets;
                rewardChart.update();
            }
        }

        document.addEventListener('DOMContentLoaded', () => {
            initChart();
            const tooltip = document.getElementById('tooltip');
            const widgets = document.querySelectorAll('.widget[data-tooltip]');

            widgets.forEach(widget => {
                widget.addEventListener('mouseenter', (e) => {
                    tooltip.innerText = widget.getAttribute('data-tooltip');
                    tooltip.style.opacity = '1';
                });

                widget.addEventListener('mousemove', (e) => {
                    const x = e.clientX + 15;
                    const y = e.clientY + 15;
                    const maxX = window.innerWidth - tooltip.offsetWidth - 20;
                    const maxY = window.innerHeight - tooltip.offsetHeight - 20;
                    tooltip.style.left = Math.min(x, maxX) + 'px';
                    tooltip.style.top = Math.min(y, maxY) + 'px';
                });

                widget.addEventListener('mouseleave', () => {
                    tooltip.style.opacity = '0';
                });
            });
        });

        setInterval(updateStats, 2000);
        window.onload = updateStats;
    </script>
</head>
<body>
    <div id="tooltip"></div>
    <div class="view-container">
        <div id="dashboard-view">
            <!-- Row 1: Stats -->
            <div class="widget" style="grid-column: span 1;" data-tooltip="Highest and most recent game scores.">
                <h2>Game Scores <div id="live-indicator" class="live-indicator"></div></h2>
                <div class="stat-row">
                    <span>Best</span>
                    <span id="game_scores_best" style="font-weight:bold; color:#00f3ff;">0.00</span>
                </div>
                <div class="stat-row">
                    <span>Last</span>
                    <span id="game_scores_last" style="font-weight:bold; color:#00f3ff;">0.00</span>
                </div>
            </div>

            <div class="widget" data-tooltip="Current training metrics.">
                <h2>Training Status</h2>
                <div class="stat-row">
                    <span>Total Timesteps</span>
                    <span id="timesteps" style="font-weight:bold; color:#00f3ff;">0</span>
                </div>
                <div class="stat-row">
                    <span>Mario Deaths</span>
                    <span id="episodes" style="font-weight:bold; color:#00f3ff;">0</span>
                </div>
                <div class="stat-row">
                    <span>Current Status</span>
                    <span id="training-status" style="color:#777;">IDLE</span>
                </div>
            </div>

            <div class="widget" data-tooltip="Average scores for each training version.">
                <h2>Average Scores</h2>
                <div id="average-scores-container" style="flex-grow: 1; overflow-y: auto;">
                    <!-- Averages will be populated by JavaScript -->
                    <div class="stat-row"><span>No Averages Yet</span></div>
                </div>
            </div>

            <!-- Row 2: Graph (Spans all 3 columns) -->
            <div class="widget" style="grid-column: span 3;" data-tooltip="Reward history. Colors indicate different versions.">
                <h2>Reward History (Smoothed)</h2>
                <div style="flex-grow: 1; position: relative;">
                    <canvas id="rewardChart"></canvas>
                </div>
            </div>

            <!-- Row 3: Log (2 cols) and Controls (1 col) -->
            <div class="widget" style="grid-column: span 2;" data-tooltip="Live system log.">
                <h2>System Log</h2>
                <div class="log-container" id="log-container">Initializing...</div>
            </div>

            <div class="widget" data-tooltip="Start/Stop controls.">
                <h2>System Control</h2>
                <div class="btn-container">
                    <button class="control-btn start-btn" onclick="startTraining()">START</button>
                    <button class="control-btn stop-btn" onclick="stopTraining()">STOP</button>
                </div>
                <div id="status-msg">READY</div>
            </div>
        </div>
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/data')
def get_data():
    data = {"timesteps": 0, "episodes": 0, "best_reward": 0, "last_reward": 0, "status": "IDLE", "logs": [], "chart_data": None, "average_scores": {}}
    
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                data.update(json.load(f))
        except:
            pass
            
    # Read logs
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, 'r') as f:
                lines = f.readlines()
                data["logs"] = [line.strip() for line in lines[-20:]] # Last 20 lines
        except:
            data["logs"] = ["Error reading log file."]

    # Read reward history from ALL monitor files and organize by session
    try:
        monitor_files = glob.glob(os.path.join(LOGS_DIR, "*monitor*.csv"))
        
        if monitor_files:
            # Sort by modification time to ensure consistent version numbering
            monitor_files.sort(key=os.path.getmtime)
            
            datasets = []
            labels = []
            average_scores = {} # New dictionary for averages
            
            # Tron Colors: Cyan and Orange (Dimmed)
            colors = [
                'rgba(0, 243, 255, 0.7)',   # Neon Cyan (0.7 opacity)
                'rgba(255, 159, 0, 0.7)'    # Neon Orange (0.7 opacity)
            ]
            
            current_index = 0
            last_point = None # To connect lines
            
            for i, file in enumerate(monitor_files):
                try:
                    df = pd.read_csv(file, skiprows=1)
                    if 'r' in df.columns:
                        rewards = df['r'].tolist()
                        if not rewards:
                            continue
                        
                        # Calculate average for this version
                        version_label = f'Ver 1.{i}'
                        average_scores[version_label] = sum(rewards) / len(rewards)
                        
                        # Create dataset for chart
                        data_points = []
                        
                        if last_point:
                            data_points.append(last_point)
                            
                        for j, r in enumerate(rewards):
                            x_coord = current_index + j + 1
                            point = {'x': x_coord, 'y': r}
                            data_points.append(point)
                            
                            if j == len(rewards) - 1:
                                last_point = point
                        
                        color = colors[i % len(colors)]
                        datasets.append({
                            'label': version_label,
                            'data': data_points,
                            'borderColor': color,
                            'backgroundColor': color.replace('0.7)', '0.1)'), # Very transparent fill
                            'borderWidth': 2,
                            'pointRadius': 3, # Visible dots
                            'pointBackgroundColor': color, # Glowing dot center
                            'pointBorderColor': '#000', # Dark border for dot
                            'pointHoverRadius': 6,
                            'fill': True,
                            'tension': 0.2 # Less loopy
                        })
                        
                        current_index += len(rewards)
                except Exception as e:
                    print(f"Error reading {file}: {e}")
            
            labels = list(range(1, current_index + 1))
            
            data["chart_data"] = {
                "labels": labels,
                "datasets": datasets
            }
            data["average_scores"] = average_scores # Add average scores to data
            
    except Exception as e:
        print(f"Error reading reward history: {e}")
        data["chart_data"] = None
            
    return jsonify(data)

@app.route('/stop', methods=['POST'])
def stop_training():
    with open(STOP_FILE, 'w') as f:
        f.write("STOP")
    return jsonify({"status": "stopping"})

@app.route('/start', methods=['POST'])
def start_training():
    if os.path.exists(STOP_FILE):
        os.remove(STOP_FILE)
    
    try:
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, 'r') as f:
                    data = json.load(f)
                data["status"] = "STARTING"
                with open(DATA_FILE, 'w') as f:
                    json.dump(data, f)
            except: pass
        
        python_executable = sys.executable
        
        with open(LOG_FILE, "w") as log_file:
            subprocess.Popen(
                [python_executable, TRAIN_SCRIPT], 
                shell=False,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                cwd=SRC_DIR
            )
            
        return jsonify({"status": "started"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/log')
def get_log():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r') as f:
            return f.read().replace('\n', '<br>')
    return "No log file found."

@app.route('/background.png')
def background():
    return send_from_directory('.', 'background.png')

if __name__ == '__main__':
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)

    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'w') as f:
            json.dump({"timesteps": 0, "episodes": 0, "best_reward": 0, "last_reward": 0, "status": "IDLE"}, f)
            
    if os.path.exists(STOP_FILE):
        os.remove(STOP_FILE)
        
    print("Starting Monitor Web App on http://0.0.0.0:5002")
    app.run(debug=True, host='0.0.0.0', port=5002)
