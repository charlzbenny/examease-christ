# ExamEase CHRIST - Exam Attendance, Hall Utilisation & Academic Performance Dashboard
# Run with:  python -m streamlit run app.py
import os
import time

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="ExamEase CHRIST", page_icon="🎓", layout="wide")

# ---------------------------------------------------------------- look and feel
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.alpha": 0.25, "grid.linestyle": "--",
    "axes.axisbelow": True, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.fontsize": 8, "legend.frameon": False,
})

st.markdown("""
<style>
div[data-testid="stMetric"] {
    border: 1px solid rgba(128, 128, 128, 0.35);
    border-radius: 10px;
    padding: 12px 16px;
}
.block-container {padding-top: 2rem;}
</style>
""", unsafe_allow_html=True)

PHASES = ["CIA", "Mid-Sem", "End-Sem"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
GRADES = ["O", "A+", "A", "B+", "B", "C", "F"]
GRADE_COLORS = ["#1a9850", "#66bd63", "#a6d96a", "#fee08b", "#fdae61", "#f46d43", "#d73027"]
BLUE = "#0b3d91"
GREEN = "#2e9e6b"
AMBER = "#f2a900"
RED = "#d64541"
ATTEND_COLORS = {"Present": GREEN, "Absent": RED}
LIVE_STATES = ["Present", "Not arrived yet", "Absent"]
LIVE_COLORS = {"Present": GREEN, "Not arrived yet": AMBER, "Absent": RED}


# ---------------------------------------------------------------- load data
@st.cache_data
def load_data():
    # works whether the CSV is inside a "data" folder or next to app.py
    path = "data/exam_data.csv" if os.path.exists("data/exam_data.csv") else "exam_data.csv"
    d = pd.read_csv(path)
    d["exam_date"] = pd.to_datetime(d["exam_date"])
    return d


df = load_data()
all_depts = sorted(df["department"].unique())
all_blocks = sorted(df["block"].unique())
MIN_DATE = df["exam_date"].min().date()
MAX_DATE = df["exam_date"].max().date()


# ---------------------------------------------------------------- helper functions
def show(fig):
    st.pyplot(fig)
    plt.close(fig)


def bar_chart(series, title, xlabel, ylabel, horizontal=False, color=BLUE, fmt="%.1f"):
    fig, ax = plt.subplots(figsize=(6, 3.6))
    if horizontal:
        bars = ax.barh(series.index.astype(str), series.values, color=color)
        ax.grid(False, axis="y")
        ax.grid(True, axis="x")
        ax.margins(x=0.15)
    else:
        bars = ax.bar(series.index.astype(str), series.values, color=color)
        plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
        ax.margins(y=0.15)
    ax.bar_label(bars, fmt=fmt, fontsize=8, padding=2)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    fig.tight_layout()
    return fig


def box_chart(d, group_col, value_col, groups, title, ylabel):
    fig, ax = plt.subplots(figsize=(6, 3.6))
    box = ax.boxplot([d[d[group_col] == g][value_col] for g in groups], patch_artist=True)
    for b in box["boxes"]:
        b.set(facecolor="#9ecae1", edgecolor=BLUE)
    for m in box["medians"]:
        m.set(color=RED, linewidth=2)
    ax.set_xticks(range(1, len(groups) + 1))
    ax.set_xticklabels(groups, rotation=30, ha="right")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    fig.tight_layout()
    return fig


def trend_line(ax, x, y):
    m, b = np.polyfit(x, y, 1)
    xs = np.array([x.min(), x.max()])
    ax.plot(xs, m * xs + b, color=RED, linestyle="--", label="trend line")
    ax.legend()


def hall_usage(d):
    g = d.groupby(["exam_date", "session", "hall_id", "block", "hall_capacity"]).size().reset_index(name="students")
    g["occupancy"] = g["students"] / g["hall_capacity"] * 100
    return g


def get_kpis(d, hall_d):
    p = d[d["attendance_status"] == "Present"]
    return {
        "total": len(d),
        "attendance": len(p) / len(d) * 100,
        "pass": (p["result"] == "Pass").mean() * 100,
        "marks": p["percentage"].mean(),
        "time": p["time_spent_min"].mean(),
        "peak": hall_usage(hall_d)["occupancy"].max(),
    }


def clock_text(minute_of_day):
    h, m = divmod(minute_of_day, 60)
    return f"{h % 12 or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"


def reset_all():
    # Reset button: removing a widget's saved value sends it back to its default
    for key in ["phase_choice", "depts", "blocks", "start_date", "end_date"]:
        st.session_state.pop(key, None)


# ---------------------------------------------------------------- header
top = st.columns([6, 1, 1])
with top[0]:
    st.title("ExamEase CHRIST")
    st.caption("Exam attendance, hall utilisation and academic performance - CIA, Mid-Sem and End-Sem "
               "(sample data created for this project)")
with top[1]:
    st.write("")
    st.button("Reset", on_click=reset_all)

# exam phase buttons
phase_choice = st.radio("Exam phase", ["All", "CIA", "Mid-Sem", "End-Sem"], horizontal=True,
                        key="phase_choice", label_visibility="collapsed")
phases = PHASES if phase_choice == "All" else [phase_choice]

# ---------------------------------------------------------------- sidebar filters
st.sidebar.header("Filters")
depts = st.sidebar.multiselect("Department", all_depts, default=all_depts, key="depts")
blocks = st.sidebar.multiselect("Block", all_blocks, default=all_blocks, key="blocks")
start_date = st.sidebar.date_input("From date", MIN_DATE, min_value=MIN_DATE, max_value=MAX_DATE, key="start_date")
end_date = st.sidebar.date_input("To date", MAX_DATE, min_value=MIN_DATE, max_value=MAX_DATE, key="end_date")

phase_text = "all exam phases" if phase_choice == "All" else phase_choice
st.caption(f"Showing {phase_text} | {start_date:%d %b %Y} to {end_date:%d %b %Y}")

in_period = (df["exam_date"] >= pd.to_datetime(start_date)) & (df["exam_date"] <= pd.to_datetime(end_date))
hall_df = df[df["exam_phase"].isin(phases) & df["block"].isin(blocks) & in_period]
data = hall_df[hall_df["department"].isin(depts)].copy()   # hall charts use hall_df (halls are shared by departments)

if data.empty:
    st.warning("No records match these filters.")
    st.stop()

with top[2]:
    st.write("")
    export = data.copy()
    export["exam_date"] = export["exam_date"].dt.date
    st.download_button("Export", export.to_csv(index=False), "examease_filtered.csv", "text/csv")

data["absent_pct"] = (data["attendance_status"] == "Absent") * 100   # mean of this column = absent %
present = data[data["attendance_status"] == "Present"].copy()        # students who wrote the exam
if present.empty:
    st.warning("No student wrote an exam in this selection.")
    st.stop()
present["pass_pct"] = (present["result"] == "Pass") * 100            # mean of this column = pass %

# ---------------------------------------------------------------- KPIs
k = get_kpis(data, hall_df)
b = get_kpis(df, df)
c = st.columns(6)
c[0].metric("Exam Seats", f"{k['total']:,}", f"{k['total'] - b['total']:+,} vs overall")
c[1].metric("Attendance %", f"{k['attendance']:.1f}%", f"{k['attendance'] - b['attendance']:+.1f} vs overall")
c[2].metric("Pass %", f"{k['pass']:.1f}%", f"{k['pass'] - b['pass']:+.1f} vs overall")
c[3].metric("Avg Marks %", f"{k['marks']:.1f}", f"{k['marks'] - b['marks']:+.1f} vs overall")
c[4].metric("Avg Time in Hall", f"{k['time']:.0f} min", f"{k['time'] - b['time']:+.0f} vs overall")
c[5].metric("Peak Hall Occupancy", f"{k['peak']:.0f}%", f"{k['peak'] - b['peak']:+.0f} vs overall", delta_color="inverse")
st.caption("The small numbers compare your current filter with the full dataset.")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    ["Attendance", "Hall Utilisation", "Academic Outcomes", "Time & Insights", "Live Exam Day", "Data"])

# ---------------------------------------------------------------- TAB 1: attendance
with tab1:
    col1, col2 = st.columns(2)
    with col1:
        counts = data["attendance_status"].value_counts()
        fig, ax = plt.subplots(figsize=(6, 3.6))
        ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%", startangle=90,
               colors=[ATTEND_COLORS[s] for s in counts.index],
               pctdistance=0.78, textprops={"fontsize": 9},
               wedgeprops={"width": 0.45, "edgecolor": "white"})
        ax.set_title("Attendance status")
        show(fig)
    with col2:
        by_dept = data.groupby("department")["absent_pct"].mean().sort_values()
        show(bar_chart(by_dept, "Absentee % by department", "Absent %", "", horizontal=True, color=RED))

    col3, col4 = st.columns(2)
    with col3:
        by_day = data.groupby("weekday")["absent_pct"].mean().reindex(DAYS).dropna()
        show(bar_chart(by_day, "Absentee % by weekday", "Weekday", "Absent %", color=RED))
    with col4:
        by_session = data.groupby("session")["absent_pct"].mean()
        by_session.index = by_session.index.map({"FN": "FN (morning)", "AN": "AN (afternoon)"})
        show(bar_chart(by_session, "Absentee %: morning vs afternoon session", "Session", "Absent %", color=RED))

    col5, col6 = st.columns(2)
    with col5:
        fig, ax = plt.subplots(figsize=(6, 3.6))
        ax.hist(present["arrival_delay_min"], bins=30, color=BLUE, edgecolor="white")
        ax.axvline(0, color=RED, linestyle="--")
        ax.text(0.5, ax.get_ylim()[1] * 0.92, "exam starts", color=RED, fontsize=8)
        ax.set_title("When do students arrive?")
        ax.set_xlabel("Minutes after exam start (negative = early)")
        ax.set_ylabel("Students")
        fig.tight_layout()
        show(fig)
    with col6:
        by_course = data.groupby("course_name")["absent_pct"].mean().nlargest(10).sort_values()
        show(bar_chart(by_course, "Top 10 courses by absentee %", "Absent %", "", horizontal=True, color=RED))

# ---------------------------------------------------------------- TAB 2: halls
with tab2:
    st.caption("Hall charts use the exam phase, block and date filters. The department filter is ignored "
               "because halls are shared by all departments.")
    usage = hall_usage(hall_df)
    col1, col2 = st.columns(2)
    with col1:
        per_hall = usage.groupby("hall_id")["occupancy"].agg(["mean", "max"])
        per_hall.columns = ["Average", "Peak"]
        fig, ax = plt.subplots(figsize=(6, 4.2))
        per_hall.sort_values("Average").plot(kind="barh", ax=ax, color=[BLUE, AMBER], width=0.75)
        ax.axvline(90, color=RED, linestyle="--")
        ax.grid(False, axis="y")
        ax.grid(True, axis="x")
        ax.set_title("Hall occupancy vs capacity")
        ax.set_xlabel("Occupancy %   (red line = 90%, overcrowded)")
        ax.set_ylabel("")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2)
        fig.tight_layout()
        show(fig)
    with col2:
        usage["order"] = usage["session"].map({"FN": 0, "AN": 1})
        usage = usage.sort_values(["exam_date", "order"])
        usage["slot"] = usage["exam_date"].dt.strftime("%d %b") + " " + usage["session"]
        pivot = usage.pivot_table(index="hall_id", columns="slot", values="occupancy")
        pivot = pivot.reindex(columns=usage["slot"].unique())
        fig, ax = plt.subplots(figsize=(6, 4.2))
        ax.grid(False)
        im = ax.imshow(pivot.values, cmap="YlOrRd", vmin=0, vmax=100, aspect="auto")
        ax.set_xticks(range(len(pivot.columns)))
        ax.set_xticklabels(pivot.columns, rotation=45, ha="right")
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels(pivot.index)
        for i in range(pivot.shape[0]):
            for j in range(pivot.shape[1]):
                if not np.isnan(pivot.values[i, j]):
                    ax.text(j, i, f"{pivot.values[i, j]:.0f}", ha="center", va="center", fontsize=7)
        fig.colorbar(im, ax=ax, label="Occupancy %")
        ax.set_title("Occupancy % - hall vs exam slot")
        fig.tight_layout()
        show(fig)

    col3, col4 = st.columns(2)
    with col3:
        ct = pd.crosstab(hall_df["block"], hall_df["attendance_status"])
        fig, ax = plt.subplots(figsize=(6, 3.6))
        ct.plot(kind="bar", stacked=True, ax=ax, color=[ATTEND_COLORS[s] for s in ct.columns], rot=30)
        ax.set_title("Block-wise attendance")
        ax.set_xlabel("")
        ax.set_ylabel("Students")
        ax.legend(title="")
        fig.tight_layout()
        show(fig)
    with col4:
        st.write("**Hall allocation flags**")
        usage["over"] = (usage["occupancy"] > 90).astype(int)
        usage["under"] = (usage["occupancy"] < 40).astype(int)
        flags = usage.groupby("hall_id")[["over", "under"]].sum()
        flags.columns = ["Overcrowded slots (>90%)", "Underused slots (<40%)"]
        st.dataframe(flags.sort_values("Overcrowded slots (>90%)", ascending=False))

# ---------------------------------------------------------------- TAB 3: academics
with tab3:
    course_pass = present.groupby("course_name")["pass_pct"].mean().sort_values()
    col1, col2 = st.columns(2)
    with col1:
        pf = pd.DataFrame({"Pass": course_pass, "Fail": 100 - course_pass})
        fig, ax = plt.subplots(figsize=(6, 5.5))
        pf.plot(kind="barh", stacked=True, ax=ax, color=[GREEN, RED], width=0.75)
        ax.grid(False, axis="y")
        ax.grid(True, axis="x")
        ax.set_title("Pass / Fail % by course")
        ax.set_xlabel("%")
        ax.set_ylabel("")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2)
        fig.tight_layout()
        show(fig)
    with col2:
        grades = present["grade"].value_counts().reindex(GRADES, fill_value=0)
        show(bar_chart(grades, "Grade distribution", "Grade", "Students", color=GRADE_COLORS, fmt="%d"))

    col3, col4 = st.columns(2)
    with col3:
        if phase_choice == "All":
            trend = present.groupby(["exam_phase", "department"])["percentage"].mean().unstack()
            trend = trend.reindex(PHASES).dropna(how="all")
            fig, ax = plt.subplots(figsize=(6, 3.6))
            trend.plot(marker="o", ax=ax)
            ax.set_title("Average marks %: CIA -> Mid-Sem -> End-Sem")
            ax.set_xlabel("")
            ax.set_ylabel("Average marks %")
            ax.legend(fontsize=7, ncol=2)
            fig.tight_layout()
            show(fig)
        else:
            dept_marks = present.groupby("department")["percentage"].mean().sort_values()
            show(bar_chart(dept_marks, f"Average marks % by department ({phase_choice})", "Marks %", "", horizontal=True))
    with col4:
        show(box_chart(present, "department", "percentage", sorted(present["department"].unique()),
                       "Marks % by department", "Marks %"))

    col5, col6 = st.columns(2)
    with col5:
        st.write("**Top 10 students (average marks %)**")
        best = present.groupby(["reg_no", "name", "department"])["percentage"].mean().round(1).nlargest(10)
        st.dataframe(best.reset_index())
    with col6:
        st.write("**5 toughest courses (lowest pass %)**")
        st.dataframe(course_pass.head(5).round(1).reset_index())

# ---------------------------------------------------------------- TAB 4: time and insights
with tab4:
    col1, col2 = st.columns(2)
    with col1:
        show(box_chart(present, "exam_phase", "time_spent_min", [p for p in PHASES if p in present["exam_phase"].values],
                       "Time spent in hall by exam phase", "Minutes"))
    with col2:
        fig, ax = plt.subplots(figsize=(6, 3.6))
        ax.scatter(present["time_spent_min"], present["percentage"], alpha=0.4, color=BLUE)
        trend_line(ax, present["time_spent_min"], present["percentage"])
        ax.set_title("Time spent vs marks %")
        ax.set_xlabel("Time spent (min)")
        ax.set_ylabel("Marks %")
        ax.grid(True, axis="x")
        fig.tight_layout()
        show(fig)

    pv = present.pivot_table(index=["reg_no", "course_code"], columns="exam_phase", values="percentage")
    r = None
    col3, col4 = st.columns(2)
    with col3:
        if "CIA" in pv.columns and "End-Sem" in pv.columns:
            pv = pv.dropna(subset=["CIA", "End-Sem"])
        if "CIA" in pv.columns and "End-Sem" in pv.columns and len(pv) > 2:
            r = pv["CIA"].corr(pv["End-Sem"])
            fig, ax = plt.subplots(figsize=(6, 3.6))
            ax.scatter(pv["CIA"], pv["End-Sem"], alpha=0.4, color=BLUE)
            trend_line(ax, pv["CIA"], pv["End-Sem"])
            ax.set_title(f"CIA vs End-Sem marks % (r = {r:.2f})")
            ax.set_xlabel("CIA marks %")
            ax.set_ylabel("End-Sem marks %")
            ax.grid(True, axis="x")
            fig.tight_layout()
            show(fig)
        else:
            st.info("Choose **All** exam phases at the top to see the CIA vs End-Sem chart.")
    with col4:
        st.write("**Correlation table** (+1 = move together, -1 = opposite)")
        corr = present[["previous_cgpa", "backlog_count", "arrival_delay_min", "time_spent_min", "percentage"]].corr()
        st.dataframe(corr.style.background_gradient(cmap="RdBu_r", vmin=-1, vmax=1).format("{:.2f}"))

    if r is not None:
        risk = pv[pv["CIA"] < 45]
        if len(risk) > 0:
            st.write(f"**At-risk flag:** {len(risk)} student-course records had CIA below 45%. "
                     f"Their average End-Sem marks: {risk['End-Sem'].mean():.1f}% "
                     f"(overall {pv['End-Sem'].mean():.1f}%).")

    st.subheader("Auto-generated insights")
    tips = []
    dept_abs = data.groupby("department")["absent_pct"].mean()
    tips.append(f"- Highest absenteeism: **{dept_abs.idxmax()}** ({dept_abs.max():.1f}%)")
    day_abs = data.groupby("weekday")["absent_pct"].mean()
    tips.append(f"- Most absentees on **{day_abs.idxmax()}** ({day_abs.max():.1f}%)")
    tips.append(f"- Toughest course: **{course_pass.index[0]}** (pass rate {course_pass.iloc[0]:.1f}%)")
    busiest = hall_usage(hall_df)
    w = busiest.loc[busiest["occupancy"].idxmax()]
    tips.append(f"- Most crowded hall slot: **{w['hall_id']}** on {w['exam_date']:%d %b} {w['session']} "
                f"({w['occupancy']:.0f}% full)")
    if r is not None:
        tips.append(f"- CIA and End-Sem marks have a correlation of **{r:.2f}**")
    over_slots = int((busiest["occupancy"] > 90).sum())
    under_slots = int((busiest["occupancy"] < 40).sum())
    tips.append(f"- Recommendation: **{over_slots}** hall slots are overcrowded (>90%) and **{under_slots}** are "
                f"underused (<40%) - move students from crowded halls to underused ones.")
    st.info("\n".join(tips))

# ---------------------------------------------------------------- TAB 5: live exam day
with tab5:
    st.markdown("### :green[●] Live Exam Day Monitor")
    st.caption("Pick an exam session and move the clock to see how students arrive at each hall. "
               "Arrival times are replayed from the sample data. This tab does not use the sidebar filters.")

    # --- step 1: choose the exam session
    slots = df[["exam_date", "session", "exam_phase"]].drop_duplicates()
    slots["order"] = slots["session"].map({"FN": 0, "AN": 1})
    slots = slots.sort_values(["exam_date", "order"]).reset_index(drop=True)
    session_name = {"FN": "Morning (FN)", "AN": "Afternoon (AN)"}
    labels = [f"{s.exam_date:%d %b %Y}  |  {session_name[s.session]}  |  {s.exam_phase}" for s in slots.itertuples()]
    choice = st.selectbox("1. Choose the exam session", labels)
    row = slots.iloc[labels.index(choice)]
    slot = df[(df["exam_date"] == row["exam_date"]) & (df["session"] == row["session"])]
    start_minute = 570 if row["session"] == "FN" else 840      # 09:30 AM or 02:00 PM
    st.caption(f"Exam starts at {clock_text(start_minute)}. Students may enter from {clock_text(start_minute - 40)} "
               f"and entry closes at {clock_text(start_minute + 30)}. "
               f"{len(slot)} students in {slot['hall_id'].nunique()} halls.")

    # --- step 2: choose the time
    now = st.select_slider("2. Move the clock", options=list(range(-40, 46)), value=-40,
                           format_func=lambda m: clock_text(start_minute + m))
    run = st.button("▶ Play replay (the clock moves by itself)")

    # --- manual check-in: the invigilator types a register number and the student counts as Present
    if "checked_in" not in st.session_state:
        st.session_state["checked_in"] = []
    with st.expander("Manual check-in (type a register number)"):
        with st.form("checkin_form", clear_on_submit=True):
            f1, f2 = st.columns([3, 1])
            reg_text = f1.text_input("Register number")
            go = f2.form_submit_button("Mark arrived")
        if go:
            if reg_text.strip().isdigit() and int(reg_text) in slot["reg_no"].values:
                who = slot[slot["reg_no"] == int(reg_text)].iloc[0]["name"]
                st.session_state["checked_in"].append(int(reg_text))
                st.success(f"{who} ({reg_text}) marked as arrived.")
            else:
                st.error("This register number is not in the selected exam session.")
    checked = st.session_state["checked_in"]

    holder = st.empty()

    def render(now):
        s = slot.copy()
        s["live"] = "Not arrived yet"
        s.loc[(s["attendance_status"] == "Present") & (s["arrival_delay_min"] <= now), "live"] = "Present"
        if now >= 30:                                   # entry closed -> remaining students are absent
            s.loc[s["attendance_status"] == "Absent", "live"] = "Absent"
        s.loc[s["reg_no"].isin(checked), "live"] = "Present"     # manual check-ins always count

        # status line + progress bar
        if now < 0:
            msg = f"Exam starts in {-now} min"
        elif now == 0:
            msg = "Exam is starting now"
        elif now < 30:
            msg = f"Exam started {now} min ago - entry still open"
        else:
            msg = "Entry closed - students who have not come are marked absent"
        st.progress((now + 40) / 85, text=f"{clock_text(start_minute + now)}  -  {msg}")

        # numbers
        total = len(s)
        arrived = int((s["live"] == "Present").sum())
        waiting = int((s["live"] == "Not arrived yet").sum())
        absent = int((s["live"] == "Absent").sum())
        capacity = s.drop_duplicates("hall_id")["hall_capacity"].sum()
        m = st.columns(5)
        m[0].metric("Students expected", total)
        m[1].metric("Arrived", arrived, f"{arrived / total * 100:.0f}% of expected", delta_color="off")
        m[2].metric("Yet to arrive", waiting)
        m[3].metric("Absent", absent)
        m[4].metric("Seats filled", f"{arrived / capacity * 100:.0f}%")

        halls = s.groupby(["hall_id", "live"]).size().unstack(fill_value=0).reindex(columns=LIVE_STATES, fill_value=0)
        cap = s.drop_duplicates("hall_id").set_index("hall_id")["hall_capacity"].reindex(halls.index)

        left, right = st.columns([3, 2])
        with left:
            fig, ax = plt.subplots(figsize=(6, 4.2))
            halls.plot(kind="barh", stacked=True, ax=ax, color=[LIVE_COLORS[x] for x in LIVE_STATES], width=0.7)
            ax.scatter(cap.values, range(len(halls)), marker="|", s=260, color="black", zorder=3,
                       label="Seat capacity")
            ax.invert_yaxis()
            ax.grid(False, axis="y")
            ax.grid(True, axis="x")
            ax.set_title("Hall-wise status")
            ax.set_xlabel("Students")
            ax.set_ylabel("")
            ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=4)
            fig.tight_layout()
            show(fig)
        with right:
            minutes = np.arange(-40, 46)
            delays = slot.loc[slot["attendance_status"] == "Present", "arrival_delay_min"]
            curve = [int((delays <= t).sum()) for t in minutes]
            fig, ax = plt.subplots(figsize=(5, 4.2))
            ax.plot(minutes, curve, color=GREEN, linewidth=2)
            ax.fill_between(minutes, curve, color=GREEN, alpha=0.15)
            ax.axvline(0, color="grey", linestyle="--")
            ax.text(1, max(curve) * 0.05, "exam starts", rotation=90, color="grey", fontsize=8)
            ax.axvline(now, color=RED)
            ax.scatter([now], [curve[now + 40]], color=RED, zorder=3)
            ax.set_title("Students arrived over time")
            ax.set_xlabel("Minutes from exam start")
            ax.set_ylabel("Students arrived")
            fig.tight_layout()
            show(fig)

        # hall table with a simple status word
        table = halls.copy()
        table.insert(0, "Capacity", cap)
        table["Filled %"] = (table["Present"] / table["Capacity"] * 100).round(0)

        def hall_status(p):
            if p >= 90:
                return "Almost full"
            if p >= 50:
                return "Filling up"
            if p > 0:
                return "Few arrived"
            return "Empty"

        table["Status"] = table["Filled %"].apply(hall_status)
        table = table.rename(columns={"Present": "Arrived", "Not arrived yet": "Yet to arrive"})
        table.index.name = "Hall"
        crowded = table[table["Filled %"] >= 90].index.tolist()
        if crowded:
            st.warning("Crowded halls (90% or more seats taken): " + ", ".join(crowded))
        else:
            st.success("No hall is crowded right now.")
        late = int(((s["live"] == "Present") & (s["arrival_delay_min"] > 0)).sum())
        st.caption(f"Late arrivals so far (after the exam started): {late}")
        st.dataframe(table.style.background_gradient(subset=["Filled %"], cmap="YlOrRd", vmin=0, vmax=100)
                     .format({"Filled %": "{:.0f}"}))

    if run:
        for minute in range(-40, 46, 3):      # each loop = one "tick" of the clock
            with holder.container():
                render(minute)
            time.sleep(0.4)
    else:
        with holder.container():
            render(now)

# ---------------------------------------------------------------- TAB 6: data
with tab6:
    search = st.text_input("Search by register number or name")
    view = data.drop(columns="absent_pct")
    view["exam_date"] = view["exam_date"].dt.date
    if search:
        view = view[view["reg_no"].astype(str).str.contains(search) | view["name"].str.contains(search, case=False)]
    st.write(f"{len(view):,} rows x {view.shape[1]} columns")
    st.dataframe(view)
