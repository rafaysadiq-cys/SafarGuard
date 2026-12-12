<div align="center">
  <img src="SafarGuard/data/Logo.png" alt="SafarGuard Logo" width="120" />
  <h1>SafarGuard AI</h1>
  <p><strong>AI-Based Accident Risk Prediction &amp; Safe Route Recommendation System (Multan)</strong></p>
  <p>
    CS344L Artificial Intelligence Lab - Semester Project<br/>
    <strong>Department of Cyber Security, Air University, Multan Campus</strong><br/>
    Submitted to: <strong>Mr. Muhammad Asad Ullah Khalid</strong>
  </p>
</div>

---

## Project Deliverables (For Review)

| Document | Description | Link |
| :--- | :--- | :--- |
| **Final Project Report** | Complete methodology, ML evaluation, A* vs Dijkstra analysis &amp; UI walkthrough | [Docs/SafarGuard_Final_Report.docx](Docs/SafarGuard_Final_Report.docx) |
| **Presentation Slides** | 12-slide project defense deck with real results &amp; live demo overview | [Docs/SafarGuard_Presentation.pptx](Docs/SafarGuard_Presentation.pptx) |

---

## Overview

**SafarGuard** is a desktop AI navigation and road-safety analytics application built for **Multan's road network**. Unlike standard navigation apps that optimize only for shortest distance or travel time, SafarGuard predicts road-segment accident risk across different times of day (**Morning, Afternoon, Evening, Night**) using Machine Learning and finds the **safest route** using a risk-weighted **A\*** search algorithm.

---

## Key Features

1. **Safe Route Finder**
   - Compares **Safest Route** vs. **Shortest Route** side-by-side on an interactive Multan map.
   - Adjustable **Danger Avoidance ($\lambda$)** slider and **Time of Day** selector.
   - Optional **Severity-Weighted Accident Heatmap** overlay and **+ Add Location** tool.
2. **AI Route Player (How AI Thinks)**
   - Step-by-step visual playback of **A\***, **Dijkstra**, and **BFS** exploring junctions.
   - Live node inspection ($g(n)$, $h(n)$, $f(n)$) and algorithm race comparison table.
3. **Road Safety & Crash Causes**
   - **ML Model Performance:** Feature importance, confusion matrix, and accuracy comparison.
   - **Daily Commute Benchmarks:** Safety gain, detour %, and hotspots avoided across 10 Multan OD pairs.
   - **What-If Risk Simulator:** Test how road type, speed limit, surface condition, lighting, and traffic affect predicted risk.

---

## Real Dataset & Results

- **Network & Data:** `42` junctions (`locations.json`), `79` road segments (`roads.csv`), `1,608` accident records (`accidents.csv`), `316` training rows (`79 × 4` time periods).
- **ML Risk Classifiers (80/20 Stratified Split):**
  - **Decision Tree (Primary, max_depth=4):** `62.5%` test accuracy (`55.7% ± 5.2%` 5-Fold CV)
  - **Logistic Regression:** `64.1%` test accuracy
  - **Random Forest (25 trees):** `65.6%` test accuracy
- **Top Risk Features:** `junction_count` (`63.3%`), `speed_limit` (`14.3%`), `time_period_afternoon` (`7.2%`), `surface_condition_Poor` (`6.6%`).
- **A\* vs. Dijkstra (Night):** `32` vs. `37` junctions checked (`0.81 ms` vs. `0.87 ms`, route cost `22.876`).

---

## Tech Stack

- **Language:** Python 3
- **GUI & Visualization:** CustomTkinter, Matplotlib
- **Machine Learning & Data:** scikit-learn, pandas, NumPy
- **Search Algorithms:** Custom A\*, Dijkstra, and BFS (`heapq` &amp; `collections.deque`)

---

## How to Run

### Option 1: Portable Windows App (No Python or Downloads Required)
1. Download `SafarGuard.exe` from the [Latest Release](https://github.com/rafaysadiq-cys/SafarGuard/releases/latest).
2. Double-click `SafarGuard.exe` to launch the app directly on any Windows PC.

### Option 2: Run from Source
1. Navigate to the `SafarGuard` folder:
   ```bash
   cd SafarGuard
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python main.py
   ```
   Or double-click `SafarGuard/Run_SafarGuard.bat` on Windows.

---

## Team & Responsibilities

| Member | Registration ID | Responsibilities |
| :--- | :---: | :--- |
| **Abdul Rafay Sadiq** | `243705` | A\*, Dijkstra &amp; BFS search algorithms, AI Route Player, Figma UI design, CustomTkinter GUI, interactive map, Multan junction mapping &amp; system integration |
| **Maryam Ahmad** | `243626` | Machine-learning risk model (Decision Tree, Random Forest, Logistic Regression), severity-weighted risk scoring, data preparation &amp; crash-cause analytics |
