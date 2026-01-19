import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 페이지 설정
st.set_page_config(
    page_title="HR 퇴사 원인 분석 대시보드",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 데이터 로드 함수
@st.cache_data
def load_data():
    """HR 데이터를 로드하고 캐싱"""
    df = pd.read_csv("2026_01_19. HR data(csv).csv")
    return df

# 메인 함수
def main():
    st.title("📊 HR 퇴사 원인 분석 대시보드")
    st.markdown("---")
    
    # 데이터 로드
    df = load_data()
    
    # 사이드바 필터
    st.sidebar.header("🔍 필터 옵션")
    
    # 부서 필터
    departments = ["전체"] + sorted(df["Department"].unique().tolist())
    selected_dept = st.sidebar.selectbox("부서 선택", departments)
    
    # 필터링된 데이터
    if selected_dept == "전체":
        filtered_df = df.copy()
    else:
        filtered_df = df[df["Department"] == selected_dept]
    
    # ========== 1. 핵심 지표 (KPI) ==========
    st.header("📈 핵심 지표")
    
    col1, col2, col3, col4 = st.columns(4)
    
    total_employees = len(filtered_df)
    attrition_count = (filtered_df["Attrition"] == "Yes").sum()
    attrition_rate = round(attrition_count / total_employees * 100, 2) if total_employees > 0 else 0
    
    with col1:
        st.metric("전체 직원 수", f"{total_employees:,}명")
    
    with col2:
        st.metric("퇴사자 수", f"{attrition_count:,}명", delta=f"{attrition_rate}%")
    
    with col3:
        avg_income = round(filtered_df["MonthlyIncome"].mean(), 0)
        st.metric("평균 월급", f"${avg_income:,.0f}")
    
    with col4:
        overtime_rate = round((filtered_df["OverTime"] == "Yes").sum() / total_employees * 100, 1) if total_employees > 0 else 0
        st.metric("야근 비율", f"{overtime_rate}%")
    
    st.markdown("---")
    
    # ========== 2. 급여 격차 분석 ==========
    st.header("💰 급여 격차 분석: 퇴사자 vs 재직자")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # 급여 분포 비교 (박스플롯)
        fig_income_box = px.box(
            filtered_df,
            x="Attrition",
            y="MonthlyIncome",
            color="Attrition",
            title="퇴사 여부별 월급 분포",
            labels={"Attrition": "퇴사 여부", "MonthlyIncome": "월급 (USD)"},
            color_discrete_map={"Yes": "#FF6B6B", "No": "#4ECDC4"}
        )
        fig_income_box.update_layout(height=400)
        st.plotly_chart(fig_income_box, use_container_width=True)
    
    with col2:
        # 평균/중앙값 비교 테이블
        income_stats = filtered_df.groupby("Attrition")["MonthlyIncome"].agg([
            ("평균", "mean"),
            ("중앙값", "median"),
            ("최소값", "min"),
            ("최대값", "max")
        ]).round(0)
        
        st.subheader("급여 통계 비교")
        st.dataframe(income_stats.style.format("{:,.0f}"), use_container_width=True)
        
        # 차이 계산
        if "Yes" in income_stats.index and "No" in income_stats.index:
            diff_mean = income_stats.loc["No", "평균"] - income_stats.loc["Yes", "평균"]
            diff_pct = round((diff_mean / income_stats.loc["Yes", "평균"]) * 100, 1)
            st.info(f"💡 재직자가 퇴사자보다 평균 **${diff_mean:,.0f}** ({diff_pct}%) 더 높은 급여를 받고 있습니다.")
    
    # 급여 구간별 퇴사율
    st.subheader("급여 구간별 퇴사율")
    
    # 급여 구간 생성
    filtered_df["IncomeRange"] = pd.cut(
        filtered_df["MonthlyIncome"],
        bins=[0, 3000, 5000, 7000, 10000, float("inf")],
        labels=["$0-3K", "$3K-5K", "$5K-7K", "$7K-10K", "$10K+"]
    )
    
    income_range_attrition = filtered_df.groupby("IncomeRange").agg({
        "Attrition": lambda x: round((x == "Yes").sum() / len(x) * 100, 1)
    }).reset_index()
    income_range_attrition.columns = ["급여 구간", "퇴사율 (%)"]
    
    fig_income_range = px.bar(
        income_range_attrition,
        x="급여 구간",
        y="퇴사율 (%)",
        title="급여 구간별 퇴사율",
        color="퇴사율 (%)",
        color_continuous_scale="Reds"
    )
    fig_income_range.update_layout(height=350)
    st.plotly_chart(fig_income_range, use_container_width=True)
    
    st.markdown("---")
    
    # ========== 3. 야근 영향 분석 ==========
    st.header("🌙 야근(OverTime) 영향 분석")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # 야근 여부별 퇴사율 비교
        overtime_attrition = filtered_df.groupby("OverTime").agg({
            "Attrition": lambda x: round((x == "Yes").sum() / len(x) * 100, 1),
            "EmployeeNumber": "count"
        }).reset_index()
        overtime_attrition.columns = ["야근 여부", "퇴사율 (%)", "직원 수"]
        
        fig_overtime = px.bar(
            overtime_attrition,
            x="야근 여부",
            y="퇴사율 (%)",
            title="야근 여부별 퇴사율",
            color="야근 여부",
            color_discrete_map={"Yes": "#FF6B6B", "No": "#4ECDC4"},
            text="퇴사율 (%)"
        )
        fig_overtime.update_traces(texttemplate="%{text}%", textposition="outside")
        fig_overtime.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig_overtime, use_container_width=True)
        
        # 야근과 퇴사율 관계 요약
        if len(overtime_attrition) == 2:
            yes_rate = overtime_attrition[overtime_attrition["야근 여부"] == "Yes"]["퇴사율 (%)"].values[0]
            no_rate = overtime_attrition[overtime_attrition["야근 여부"] == "No"]["퇴사율 (%)"].values[0]
            if yes_rate > 0 and no_rate > 0:
                ratio = round(yes_rate / no_rate, 1)
                st.warning(f"⚠️ 야근을 하는 직원의 퇴사율이 야근을 하지 않는 직원보다 **{ratio}배** 높습니다!")
    
    with col2:
        # 야근 여부별 직원 수 및 퇴사자 수
        overtime_detail = filtered_df.groupby(["OverTime", "Attrition"]).size().reset_index(name="인원")
        overtime_detail_pivot = overtime_detail.pivot(index="OverTime", columns="Attrition", values="인원").fillna(0)
        
        fig_overtime_detail = px.bar(
            overtime_detail,
            x="OverTime",
            y="인원",
            color="Attrition",
            title="야근 여부별 직원 분포",
            labels={"OverTime": "야근 여부", "인원": "직원 수"},
            color_discrete_map={"Yes": "#FF6B6B", "No": "#4ECDC4"}
        )
        fig_overtime_detail.update_layout(height=400)
        st.plotly_chart(fig_overtime_detail, use_container_width=True)
        
        # 통계 요약
        st.dataframe(overtime_detail_pivot, use_container_width=True)
    
    st.markdown("---")
    
    # ========== 4. 부서별 이탈률 분석 ==========
    st.header("🏢 부서별 이탈률 분석")
    
    # 부서별 퇴사율 계산
    dept_attrition = filtered_df.groupby("Department").agg({
        "Attrition": lambda x: round((x == "Yes").sum() / len(x) * 100, 1),
        "EmployeeNumber": "count"
    }).reset_index()
    dept_attrition.columns = ["부서", "퇴사율 (%)", "직원 수"]
    dept_attrition = dept_attrition.sort_values("퇴사율 (%)", ascending=False)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # 부서별 퇴사율 막대 그래프
        fig_dept = px.bar(
            dept_attrition,
            x="부서",
            y="퇴사율 (%)",
            title="부서별 퇴사율",
            color="퇴사율 (%)",
            color_continuous_scale="Reds",
            text="퇴사율 (%)"
        )
        fig_dept.update_traces(texttemplate="%{text}%", textposition="outside")
        fig_dept.update_layout(height=400)
        st.plotly_chart(fig_dept, use_container_width=True)
    
    with col2:
        st.subheader("부서별 상세 통계")
        st.dataframe(dept_attrition, use_container_width=True)
        
        # Sales 부서 강조
        if "Sales" in dept_attrition["부서"].values:
            sales_rate = dept_attrition[dept_attrition["부서"] == "Sales"]["퇴사율 (%)"].values[0]
            avg_rate = dept_attrition["퇴사율 (%)"].mean()
            if sales_rate > avg_rate:
                diff = round(sales_rate - avg_rate, 1)
                st.error(f"🚨 **Sales 부서**의 퇴사율이 평균보다 **{diff}%p** 높습니다!")
    
    # 부서별 추가 분석: 급여와 야근 조합
    st.subheader("부서별 급여 및 야근 현황")
    
    dept_analysis = filtered_df.groupby("Department").agg({
        "MonthlyIncome": "mean",
        "OverTime": lambda x: round((x == "Yes").sum() / len(x) * 100, 1),
        "Attrition": lambda x: round((x == "Yes").sum() / len(x) * 100, 1)
    }).round(0)
    dept_analysis.columns = ["평균 월급", "야근 비율 (%)", "퇴사율 (%)"]
    dept_analysis = dept_analysis.sort_values("퇴사율 (%)", ascending=False)
    
    st.dataframe(dept_analysis.style.format("{:,.0f}"), use_container_width=True)
    
    st.markdown("---")
    
    # ========== 5. 추가 인사이트 ==========
    st.header("💡 추가 인사이트")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("주니어 직원 (1-3년차) 분석")
        
        # YearsAtCompany 기준으로 주니어 정의
        junior_df = filtered_df[(filtered_df["YearsAtCompany"] >= 1) & (filtered_df["YearsAtCompany"] <= 3)]
        
        if len(junior_df) > 0:
            junior_attrition_rate = round((junior_df["Attrition"] == "Yes").sum() / len(junior_df) * 100, 1)
            junior_low_satisfaction = junior_df[junior_df["JobSatisfaction"] <= 2]
            junior_high_risk_rate = round((junior_low_satisfaction["Attrition"] == "Yes").sum() / len(junior_low_satisfaction) * 100, 1) if len(junior_low_satisfaction) > 0 else 0
            
            st.metric("주니어 직원 퇴사율", f"{junior_attrition_rate}%")
            st.metric("만족도 낮은 주니어 퇴사율", f"{junior_high_risk_rate}%")
            
            if junior_high_risk_rate > junior_attrition_rate:
                st.warning(f"⚠️ JobSatisfaction이 낮은(1-2점) 주니어 직원의 퇴사율이 평균보다 높습니다!")
    
    with col2:
        st.subheader("성별/결혼 여부별 퇴사율")
        
        # 성별 퇴사율
        gender_attrition = filtered_df.groupby("Gender").agg({
            "Attrition": lambda x: round((x == "Yes").sum() / len(x) * 100, 1)
        }).reset_index()
        gender_attrition.columns = ["성별", "퇴사율 (%)"]
        
        fig_gender = px.bar(
            gender_attrition,
            x="성별",
            y="퇴사율 (%)",
            title="성별 퇴사율",
            color="성별",
            color_discrete_map={"Male": "#3498db", "Female": "#e91e63"}
        )
        fig_gender.update_layout(height=300, showlegend=False)
        st.plotly_chart(fig_gender, use_container_width=True)
    
    # ========== 하단 요약 ==========
    st.markdown("---")
    st.header("📋 분석 요약")
    
    summary_col1, summary_col2, summary_col3 = st.columns(3)
    
    with summary_col1:
        st.markdown("""
        ### 💰 급여 격차
        - 퇴사자의 평균 급여가 재직자보다 낮음
        - 낮은 급여 구간일수록 퇴사율 증가
        """)
    
    with summary_col2:
        st.markdown("""
        ### 🌙 야근 영향
        - 야근을 하는 직원의 퇴사율이 비야근 직원보다 2-3배 높음
        - Work-Life Balance가 퇴사 결정에 큰 영향
        """)
    
    with summary_col3:
        st.markdown("""
        ### 🏢 부서별 차이
        - Sales 부서의 퇴사율이 타 부서 대비 높음
        - 부서별 급여 수준과 야근 비율이 퇴사율과 연관
        """)

if __name__ == "__main__":
    main()
