import random
import datetime as dt
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="UFMS Performance Management System", layout="wide")
st.title("UFMS | Performance Management System")
st.caption("Integrated employee performance workflow · Demonstration data only")

DEPTS = ["Facility", "Security", "HR & Admin", "Branch Leadership"]
DEFAULT_KPIS = {
    "Facility": [("Preventive maintenance on time", 30, 95), ("Tickets closed within SLA", 30, 90), ("Site audit score", 25, 85), ("Consumables within budget", 15, 95)],
    "Security": [("Critical shift coverage", 40, 98), ("Incidents logged within SLA", 25, 95), ("Responses within 10 minutes", 20, 90), ("Scheduled patrols completed", 15, 90)],
    "HR & Admin": [("On-time payroll and filings", 35, 98), ("Roles filled within 20 days", 25, 75), ("Attendance/onboarding accuracy", 25, 96), ("Employee requests closed within 48 hours", 15, 85)],
    "Branch Leadership": [("Client retention", 30, 90), ("Branch SLA adherence", 30, 92), ("Budget adherence", 20, 95), ("Statutory audit compliance", 20, 98)]
}
COMPETENCIES = ["Compliance & integrity", "Client handling", "Ownership", "Teamwork & communication", "Problem-solving"]
RATING_LABELS = {1:"Unsatisfactory", 2:"Needs Improvement", 3:"Meets Expectations", 4:"Exceeds Expectations", 5:"Outstanding"}

def init_data():
    if "employees" not in st.session_state:
        rng = random.Random(7)
        rows=[]
        for i in range(1,49):
            dept=DEPTS[(i-1)%len(DEPTS)]
            rows.append({"Employee ID":f"EMP{i:03}","Employee Name":f"Employee {i:02}","Department":dept,
                         "Designation":"Executive" if i%4 else "Manager","Manager":f"{dept} Manager",
                         "Joining Date":dt.date(2024,1,1)+dt.timedelta(days=i*11),"Status":"Active"})
        st.session_state.employees=pd.DataFrame(rows)
    for key, default in [("kpi_records",{}),("appraisals",{}),("ai_analysis",{}),("development_plans",[]),("pips",[]),("rewards",{}),("audit_log",[])]:
        if key not in st.session_state: st.session_state[key]=default

def log(event, emp, details):
    st.session_state.audit_log.append({"Date":dt.datetime.now().strftime("%d-%m-%Y %H:%M"),"Employee ID":emp,"Activity":event,"Details":details})

def ai_draft(task, content, fallback):
    key=""
    try: key=st.secrets.get("GEMINI_API_KEY","")
    except Exception: pass
    if not key: return "Rule-based analysis: "+fallback
    try:
        model=st.secrets.get("GEMINI_MODEL","gemini-flash-latest")
        res=requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key":key},json={"contents":[{"parts":[{"text":task+"\n\n"+content}]}]},timeout=30)
        res.raise_for_status()
        return res.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return "AI service unavailable. Rule-based analysis: "+fallback

init_data()
employees=st.session_state.employees
st.sidebar.header("Workflow navigation")
page=st.sidebar.radio("Go to",[
    "1. Employee Management","2. KPI Calculator","3. Manager Appraisal",
    "4. AI Performance Analysis","5. Learning & Development","6. Performance Improvement Plan",
    "7. Final Rating & Rewards","8. HR Dashboard"
])
emp_options=employees["Employee ID"].tolist()

def employee_selector(label="Select employee"):
    eid=st.selectbox(label,emp_options,key=label+"_"+page)
    row=employees[employees["Employee ID"]==eid].iloc[0]
    st.caption(f"{row['Employee Name']} · {row['Department']} · {row['Designation']} · Reporting to {row['Manager']}")
    return eid,row

def kpi_score(eid):
    records=st.session_state.kpi_records.get(eid,[])
    if not records: return None
    return sum(x["Weight"]*x["Achievement Score"]/100 for x in records)

if page=="1. Employee Management":
    st.header("Employee Management")
    st.write("Maintain employee details, department, designation and reporting manager.")
    with st.form("add_employee"):
        c1,c2,c3=st.columns(3)
        eid=c1.text_input("Employee ID (unique)")
        name=c2.text_input("Employee name")
        dept=c3.selectbox("Department",DEPTS)
        designation=c1.text_input("Designation", "Executive")
        manager=c2.text_input("Reporting manager")
        joining=c3.date_input("Joining date",dt.date.today())
        submitted=st.form_submit_button("Add employee")
    if submitted:
        if not eid.strip() or not name.strip() or eid in employees["Employee ID"].values:
            st.error("Enter a name and a unique employee ID.")
        else:
            new={"Employee ID":eid.strip(),"Employee Name":name.strip(),"Department":dept,"Designation":designation,
                 "Manager":manager or "Unassigned","Joining Date":joining,"Status":"Active"}
            st.session_state.employees=pd.concat([employees,pd.DataFrame([new])],ignore_index=True)
            log("Employee created",eid,"Employee profile added")
            st.success("Employee profile added.")
            st.rerun()
    st.subheader("Employee directory")
    st.dataframe(st.session_state.employees,hide_index=True,use_container_width=True)
    st.download_button("Download employee directory (CSV)",st.session_state.employees.to_csv(index=False),"ufms_employee_directory.csv","text/csv")

elif page=="2. KPI Calculator":
    st.header("Goals, KPIs & KPI Calculator")
    eid,row=employee_selector()
    dept=row["Department"]
    defaults=DEFAULT_KPIS[dept]
    st.info("Enter the target and actual achievement for each KPI. Achievement is capped at 120% for scoring; weights must total 100%.")
    prior=st.session_state.kpi_records.get(eid,[])
    entered=[]
    for i,(name,weight,target) in enumerate(defaults):
        old=prior[i] if i<len(prior) else {}
        with st.container(border=True):
            st.markdown(f"**{name}**")
            c1,c2,c3=st.columns(3)
            w=c1.number_input("Weight (%)",0,100,int(old.get("Weight",weight)),key=f"{eid}_w{i}")
            t=c2.number_input("Target (%)",0.0,200.0,float(old.get("Target",target)),key=f"{eid}_t{i}")
            a=c3.number_input("Actual (%)",0.0,250.0,float(old.get("Actual",0)),key=f"{eid}_a{i}")
            achievement=(a/t*100) if t>0 else 0
            entered.append({"KPI":name,"Weight":w,"Target":t,"Actual":a,"Achievement Score":min(120,achievement)})
            st.caption(f"Achievement: {achievement:.1f}% · Weighted contribution: {w*min(120,achievement)/100:.2f}")
    total_weight=sum(x["Weight"] for x in entered)
    st.metric("Total KPI weight",f"{total_weight}%")
    if st.button("Save KPI scorecard",type="primary"):
        if total_weight!=100: st.error("KPI weights must total exactly 100%.")
        else:
            st.session_state.kpi_records[eid]=entered
            log("KPI scorecard saved",eid,f"KPI score {kpi_score(eid):.2f}/100")
            st.success("KPI scorecard saved and made available to manager appraisal.")
    score=kpi_score(eid)
    if score is not None: st.metric("KPI achievement score",f"{score:.2f}/100")

elif page=="3. Manager Appraisal":
    st.header("Self-Appraisal & Manager Appraisal")
    eid,row=employee_selector()
    records=st.session_state.kpi_records.get(eid,[])
    if not records:
        st.warning("Complete and save the KPI Calculator first.")
    else:
        st.subheader("KPI performance evidence")
        st.dataframe(pd.DataFrame(records),hide_index=True,use_container_width=True)
        ks=kpi_score(eid)
        st.metric("KPI score",f"{ks:.2f}/100")
        with st.form("manager_review"):
            self_comment=st.text_area("Employee self-appraisal: key achievements and challenges")
            manager_comment=st.text_area("Manager appraisal: performance evidence and feedback")
            behaviour=st.slider("Behavioural competency rating",1,5,3)
            feedback=st.slider("Client / team feedback rating",1,5,3)
            evidence=st.text_area("Supporting evidence (specific examples, dates, service records)")
            submitted=st.form_submit_button("Save appraisal",type="primary")
        if submitted:
            if not evidence.strip() or not manager_comment.strip():
                st.error("Manager feedback and supporting evidence are required.")
            else:
                # KPI score is converted to a 1-5 scale; weighting: 65% KPI, 25% behaviour, 10% feedback.
                kpi_rating=max(1,min(5,ks/20))
                final=(.65*kpi_rating)+(.25*behaviour)+(.10*feedback)
                st.session_state.appraisals[eid]={"KPI Score":ks,"KPI Rating":kpi_rating,"Behaviour":behaviour,
                    "Feedback":feedback,"Self-Appraisal":self_comment,"Manager Appraisal":manager_comment,
                    "Evidence":evidence,"Preliminary Rating":round(final,2),"Date":dt.date.today().isoformat()}
                log("Manager appraisal saved",eid,f"Preliminary score {final:.2f}/5")
                st.success("Appraisal saved. Continue to AI Performance Analysis.")
        if eid in st.session_state.appraisals:
            st.metric("Preliminary weighted rating",f"{st.session_state.appraisals[eid]['Preliminary Rating']:.2f}/5")

elif page=="4. AI Performance Analysis":
    st.header("AI Performance Analysis")
    eid,row=employee_selector()
    appraisal=st.session_state.appraisals.get(eid)
    if not appraisal:
        st.warning("Complete the Manager Appraisal first.")
    else:
        score=appraisal["Preliminary Rating"]
        st.metric("Preliminary performance rating",f"{score:.2f}/5",RATING_LABELS[max(1,min(5,round(score)))])
        if st.button("Generate performance analysis",type="primary"):
            gaps=[]
            for item in st.session_state.kpi_records.get(eid,[]):
                if item["Actual"]<item["Target"]: gaps.append(f"{item['KPI']}: actual {item['Actual']} vs target {item['Target']}")
            fallback=("Strengths: "+(", ".join(x["KPI"] for x in st.session_state.kpi_records[eid] if x["Actual"]>=x["Target"]) or "No KPI target achieved yet")+
                      ". Performance gaps: "+("; ".join(gaps) or "No KPI gaps identified")+
                      f". Suggested next step: {'recognition and stretch goals' if score>=4 else 'targeted learning and manager coaching' if score>=3 else 'structured performance support and review'}.")
            content=str({"employee":row["Employee Name"],"department":row["Department"],"appraisal":appraisal,
                         "kpis":st.session_state.kpi_records[eid]})
            result=ai_draft("Analyse this employee's performance. Identify evidence-based strengths, gaps and practical recommendations. Do not invent facts or make employment decisions.",content,fallback)
            st.session_state.ai_analysis[eid]=result
            log("AI analysis generated",eid,"Advisory analysis created")
        if eid in st.session_state.ai_analysis:
            st.subheader("Analysis summary")
            st.write(st.session_state.ai_analysis[eid])
            st.caption("AI output is advisory. HR and the manager must validate it against evidence; it must not make employment decisions.")

elif page=="5. Learning & Development":
    st.header("AI Learning & Development Plan")
    eid,row=employee_selector()
    analysis=st.session_state.ai_analysis.get(eid,"")
    if not analysis: st.info("Generate the AI Performance Analysis first. You can still record a development action below.")
    with st.form("idp_form"):
        gap=st.text_input("Performance / competency gap")
        action=st.text_area("Learning or development action")
        support=st.text_input("Support required (training, mentoring, job shadowing)")
        owner=st.text_input("Plan owner",row["Manager"])
        due=st.date_input("Target completion date",dt.date.today()+dt.timedelta(days=60))
        submitted=st.form_submit_button("Add to development plan")
    if submitted:
        if not gap.strip() or not action.strip(): st.error("Enter the gap and development action.")
        else:
            st.session_state.development_plans.append({"Employee ID":eid,"Employee":row["Employee Name"],"Gap":gap,"Action":action,
                "Support":support,"Owner":owner,"Due Date":due.isoformat(),"Status":"Not started"})
            log("Development plan added",eid,gap)
            st.success("Development action added.")
    plans=[p for p in st.session_state.development_plans if p["Employee ID"]==eid]
    if plans: st.subheader("Development plan"); st.dataframe(pd.DataFrame(plans),hide_index=True,use_container_width=True)

elif page=="6. Performance Improvement Plan":
    st.header("Performance Improvement Plan (PIP)")
    eid,row=employee_selector()
    app=st.session_state.appraisals.get(eid)
    score=app["Preliminary Rating"] if app else None
    if score is not None: st.metric("Current preliminary rating",f"{score:.2f}/5")
    if score is not None and score>=3:
        st.info("This employee is not currently in the low-performance range. A PIP should be based on documented concerns and manager/HR review.")
    with st.form("pip_form"):
        gap=st.text_area("Specific performance gap and supporting evidence")
        target=st.text_area("Expected improvement / measurable target")
        support=st.text_area("Coaching, tools or support to be provided")
        days=st.radio("PIP duration (days)",[30,60,90],horizontal=True)
        review=st.date_input("First review date",dt.date.today()+dt.timedelta(days=15))
        submitted=st.form_submit_button("Create PIP")
    if submitted:
        if not gap.strip() or not target.strip(): st.error("A documented gap and measurable target are required.")
        else:
            st.session_state.pips.append({"Employee ID":eid,"Employee":row["Employee Name"],"Department":row["Department"],
                "Gap":gap,"Target":target,"Support":support,"Duration":days,"Review Date":review.isoformat(),"Status":"Open"})
            log("PIP created",eid,f"{days}-day PIP")
            st.success("PIP recorded. HR and the manager should conduct documented check-ins.")
    pips=[p for p in st.session_state.pips if p["Employee ID"]==eid]
    if pips: st.subheader("PIP history"); st.dataframe(pd.DataFrame(pips),hide_index=True,use_container_width=True)

elif page=="7. Final Rating & Rewards":
    st.header("Final Performance Rating & Rewards")
    eid,row=employee_selector()
    app=st.session_state.appraisals.get(eid)
    if not app:
        st.warning("Complete the appraisal before finalising a rating.")
    else:
        st.write("The preliminary score is carried forward from KPI, behaviour and feedback inputs. Final rating requires manager/HR confirmation.")
        st.metric("Preliminary score",f"{app['Preliminary Rating']:.2f}/5")
        rating=st.select_slider("Confirmed final rating",options=[1,2,3,4,5],value=max(1,min(5,round(app["Preliminary Rating"]))))
        label=RATING_LABELS[rating]
        st.subheader(label)
        st.caption("Suggested outcomes are indicative only and require policy, budget, pay-equity and HR approval.")
        reward_map={1:"No merit increment recommended; review support plan",2:"Development-focused outcome; normally no merit increment",3:"Standard merit consideration",4:"Higher merit consideration and recognition",5:"Top merit consideration, formal recognition and stretch opportunity"}
        st.write("**Suggested outcome:** "+reward_map[rating])
        justification=st.text_area("Calibration / HR justification")
        if st.button("Confirm final rating and save outcome",type="primary"):
            if not justification.strip(): st.error("Add a calibration justification before confirming.")
            else:
                st.session_state.rewards[eid]={"Final Rating":rating,"Rating Label":label,"Reward Recommendation":reward_map[rating],
                    "Justification":justification,"Confirmed Date":dt.date.today().isoformat()}
                log("Final rating confirmed",eid,f"{rating} - {label}")
                st.success("Final rating and reward recommendation saved.")
        saved=st.session_state.rewards.get(eid)
        if saved:
            st.metric("Confirmed final rating",f"{saved['Final Rating']}/5",saved["Rating Label"])
            st.write(saved["Reward Recommendation"])
            st.write("**Justification:** "+saved["Justification"])

elif page=="8. HR Dashboard":
    st.header("HR Dashboard")
    df=st.session_state.employees.copy()
    apps=st.session_state.appraisals
    rewards=st.session_state.rewards
    pip_df=pd.DataFrame(st.session_state.pips)
    plan_df=pd.DataFrame(st.session_state.development_plans)
    df["Preliminary Score"]=df["Employee ID"].map({k:v["Preliminary Rating"] for k,v in apps.items()})
    df["Final Rating"]=df["Employee ID"].map({k:v["Final Rating"] for k,v in rewards.items()})
    completed=len(apps); total=len(df)
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Employees",total)
    c2.metric("Appraisals completed",completed)
    c3.metric("Pending appraisals",max(0,total-completed))
    c4.metric("Employees requiring development",int((df["Preliminary Score"].fillna(5)<3).sum()))
    st.subheader("Department-wise average performance")
    dept_avg=df.groupby("Department")["Preliminary Score"].mean().round(2).dropna()
    if not dept_avg.empty: st.bar_chart(dept_avg)
    else: st.info("No appraisal scores available yet.")
    st.subheader("Employee rating distribution")
    dist=df["Final Rating"].dropna().value_counts().sort_index()
    if not dist.empty: st.bar_chart(dist)
    else: st.info("Final rating distribution will appear after ratings are confirmed.")
    st.subheader("Appraisal completion by department")
    completion=df.assign(Completed=df["Employee ID"].isin(apps)).groupby("Department")["Completed"].agg(["sum","count"])
    completion["Pending"]=completion["count"]-completion["sum"]
    st.dataframe(completion.rename(columns={"sum":"Completed","count":"Total"}),use_container_width=True)
    st.subheader("Employees requiring development")
    dev=df[df["Preliminary Score"].notna() & (df["Preliminary Score"]<3)][["Employee ID","Employee Name","Department","Preliminary Score"]]
    st.dataframe(dev,hide_index=True,use_container_width=True)
    st.subheader("PIP status")
    if not pip_df.empty: st.dataframe(pip_df.groupby(["Status"]).size().rename("Employees").reset_index(),hide_index=True)
    else: st.info("No PIPs recorded.")
    st.subheader("Rewards and increment recommendations")
    if rewards:
        rr=df[df["Employee ID"].isin(rewards)].copy()
        rr["Reward Recommendation"]=rr["Employee ID"].map({k:v["Reward Recommendation"] for k,v in rewards.items()})
        st.dataframe(rr[["Employee ID","Employee Name","Department","Final Rating","Reward Recommendation"]],hide_index=True,use_container_width=True)
    else: st.info("No confirmed reward recommendations yet.")
    st.download_button("Download HR dashboard data (CSV)",df.to_csv(index=False),"ufms_hr_dashboard.csv","text/csv")

st.sidebar.divider()
st.sidebar.caption("Prototype: data is held in the Streamlit session and resets when the session ends. Use authorised access controls and a secure database before live deployment. AI recommendations are advisory and all ratings, PIPs and rewards require human review.")
