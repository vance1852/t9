import streamlit as st
import numpy as np
import plotly.figure_factory as ff
import plotly.graph_objects as go
from datetime import datetime, timedelta
import copy

from constants import SAMPLE_SATELLITES, SAMPLE_GROUND_STATIONS
from visibility import compute_all_windows, group_windows_by_station
from scheduler import schedule_all_stations, generate_summary

st.set_page_config(
    page_title="卫星观测计划调度系统",
    page_icon="🛰️",
    layout="wide"
)

st.title("🛰️ 低轨卫星地面站观测计划调度系统")

st.markdown("---")

with st.sidebar:
    st.header("⚙️ 参数配置")

    st.subheader("📡 地面站参数")
    selected_station = st.selectbox(
        "选择地面站",
        [gs['name'] for gs in SAMPLE_GROUND_STATIONS],
        index=0
    )

    station_idx = next(i for i, gs in enumerate(SAMPLE_GROUND_STATIONS) if gs['name'] == selected_station)

    st.markdown(f"**{selected_station}**")

    lat_deg = st.number_input(
        "纬度 (°)",
        value=np.rad2deg(SAMPLE_GROUND_STATIONS[station_idx]['latitude']),
        min_value=-90.0,
        max_value=90.0,
        step=0.1
    )

    lon_deg = st.number_input(
        "经度 (°)",
        value=np.rad2deg(SAMPLE_GROUND_STATIONS[station_idx]['longitude']),
        min_value=-180.0,
        max_value=180.0,
        step=0.1
    )

    alt = st.number_input(
        "海拔 (m)",
        value=SAMPLE_GROUND_STATIONS[station_idx]['altitude'],
        min_value=0.0,
        step=10.0
    )

    min_elev_deg = st.number_input(
        "最低观测仰角 (°)",
        value=np.rad2deg(SAMPLE_GROUND_STATIONS[station_idx]['min_elevation']),
        min_value=0.0,
        max_value=80.0,
        step=1.0
    )

    slew_time = st.number_input(
        "天线转向速度 (s/°)",
        value=SAMPLE_GROUND_STATIONS[station_idx]['slew_time_per_degree'],
        min_value=0.1,
        max_value=5.0,
        step=0.1
    )

    st.subheader("⏰ 时间范围")
    sim_duration_hours = st.slider(
        "仿真时长 (小时)",
        min_value=1,
        max_value=24,
        value=6,
        step=1
    )

    time_step = st.slider(
        "计算时间步长 (秒)",
        min_value=1,
        max_value=30,
        value=5,
        step=1
    )

    st.subheader("🛰️ 卫星优先级")
    satellite_priorities = {}
    for sat in SAMPLE_SATELLITES:
        satellite_priorities[sat['name']] = st.slider(
            f"{sat['name']} 优先级",
            min_value=1,
            max_value=10,
            value=sat['priority'],
            step=1
        )

    st.subheader("📊 过境选择")
    show_pass = st.checkbox("显示天空轨迹图", value=True)
    if show_pass:
        pass_station = st.selectbox(
            "选择地面站",
            [gs['name'] for gs in SAMPLE_GROUND_STATIONS],
            key="pass_station"
        )

def prepare_ground_stations():
    stations = copy.deepcopy(SAMPLE_GROUND_STATIONS)
    for i, gs in enumerate(stations):
        if gs['name'] == selected_station:
            gs['latitude'] = np.deg2rad(lat_deg)
            gs['longitude'] = np.deg2rad(lon_deg)
            gs['altitude'] = alt
            gs['min_elevation'] = np.deg2rad(min_elev_deg)
            gs['slew_time_per_degree'] = slew_time
    return stations

def prepare_satellites():
    sats = copy.deepcopy(SAMPLE_SATELLITES)
    for sat in sats:
        sat['priority'] = satellite_priorities[sat['name']]
    return sats

@st.cache_data
def run_calculation(ground_stations, satellites, duration_hours, time_step_sec):
    start_time = 0.0
    end_time = duration_hours * 3600.0

    all_windows = compute_all_windows(
        satellites,
        ground_stations,
        start_time,
        end_time,
        time_step_sec
    )

    all_scheduled, all_rejected = schedule_all_stations(
        all_windows,
        ground_stations,
        start_time,
        end_time
    )

    summary = generate_summary(
        all_scheduled,
        all_rejected,
        all_windows,
        ground_stations,
        start_time,
        end_time
    )

    return all_windows, all_scheduled, all_rejected, summary, start_time, end_time

ground_stations = prepare_ground_stations()
satellites = prepare_satellites()

with st.spinner("正在计算过境窗口和排程..."):
    all_windows, all_scheduled, all_rejected, summary, start_time, end_time = run_calculation(
        ground_stations, satellites, sim_duration_hours, time_step
    )

tab1, tab2, tab3 = st.tabs(["📅 排程甘特图", "📈 统计信息", "🌌 天空轨迹图"])

with tab1:
    st.header("📅 观测计划甘特图")

    station_colors = {
        'Beijing': '#4ECDC4',
        'Sanya': '#FF6B6B',
        'Kashi': '#45B7D1'
    }

    for gs in ground_stations:
        gs_name = gs['name']
        st.subheader(f"📍 {gs_name} 地面站")

        scheduled = all_scheduled.get(gs_name, [])
        windows = [w for w in all_windows if w['ground_station_name'] == gs_name]

        df_gantt = []

        for w in windows:
            sat_name = w['satellite_name']
            is_scheduled = any(
                s['satellite_name'] == sat_name and
                abs(s['start_time'] - w['start_time']) < 1.0
                for s in scheduled
            )

            if not is_scheduled:
                df_gantt.append(dict(
                    Task=f"{sat_name} (可见窗口)",
                    Start=datetime(2026, 6, 15) + timedelta(seconds=w['start_time']),
                    Finish=datetime(2026, 6, 15) + timedelta(seconds=w['end_time']),
                    Resource="可见窗口"
                ))

        for task in scheduled:
            sat_name = task['satellite_name']
            if task['pre_slew_time'] > 0:
                df_gantt.append(dict(
                    Task=f"{sat_name} (转向)",
                    Start=datetime(2026, 6, 15) + timedelta(seconds=task['slew_start']),
                    Finish=datetime(2026, 6, 15) + timedelta(seconds=task['task_start']),
                    Resource="天线转向"
                ))

            df_gantt.append(dict(
                Task=f"{sat_name} (跟踪)",
                Start=datetime(2026, 6, 15) + timedelta(seconds=task['task_start']),
                Finish=datetime(2026, 6, 15) + timedelta(seconds=task['task_end']),
                Resource="跟踪任务"
            ))

            if task['post_slew_time'] > 0:
                df_gantt.append(dict(
                    Task=f"{sat_name} (转向)",
                    Start=datetime(2026, 6, 15) + timedelta(seconds=task['task_end']),
                    Finish=datetime(2026, 6, 15) + timedelta(seconds=task['post_slew_end']),
                    Resource="天线转向"
                ))

        if df_gantt:
            colors = {
                '可见窗口': 'rgba(200, 200, 200, 0.3)',
                '天线转向': '#FFA07A',
                '跟踪任务': station_colors.get(gs_name, '#4ECDC4')
            }

            fig = ff.create_gantt(
                df_gantt,
                colors=colors,
                index_col='Resource',
                show_colorbar=True,
                group_tasks=True,
                showgrid_x=True,
                showgrid_y=True
            )

            fig.update_layout(
                height=max(300, len(df_gantt) * 20),
                xaxis_title="时间",
                yaxis_title="任务"
            )

            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("该地面站在当前时间范围内无可调度任务")

with tab2:
    st.header("📈 任务统计信息")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "总可见窗口数",
            summary['total_windows']
        )

    with col2:
        st.metric(
            "已安排任务数",
            summary['scheduled_count'],
            delta=f"{summary['scheduled_count']/max(1,summary['total_windows'])*100:.1f}%"
        )

    with col3:
        st.metric(
            "被舍弃窗口数",
            summary['rejected_count']
        )

    st.subheader("📍 各地面站情况")

    for gs in ground_stations:
        gs_name = gs['name']
        gs_stats = summary['by_station'].get(gs_name, {})
        util = gs_stats.get('utilization', {})

        with st.expander(f"{gs_name} - 利用率: {util.get('utilization_percent', 0):.1f}%"):
            col_a, col_b, col_c = st.columns(3)
            col_a.metric("已安排", gs_stats.get('scheduled', 0))
            col_b.metric("被舍弃", gs_stats.get('rejected', 0))
            col_c.metric("跟踪时长", f"{util.get('scheduled_duration', 0)/60:.1f} 分钟")

            st.write(f"天线转向总时长: {util.get('slew_duration', 0)/60:.1f} 分钟")
            st.write(f"总仿真时长: {util.get('total_duration', 0)/3600:.1f} 小时")

    st.subheader("🛰️ 各卫星任务完成情况")

    sat_df = []
    for sat_name, stats in summary['by_satellite'].items():
        sat_df.append({
            '卫星': sat_name,
            '总窗口': stats['total'],
            '已安排': stats['scheduled'],
            '被舍弃': stats['rejected'],
            '完成率': f"{stats['scheduled']/max(1,stats['total'])*100:.1f}%"
        })

    st.table(sat_df)

    st.subheader("❌ 被舍弃窗口详情")

    rejected_list = []
    for gs_name, rejects in all_rejected.items():
        for r in rejects:
            rejected_list.append({
                '地面站': gs_name,
                '卫星': r['satellite_name'],
                '窗口开始': f"{r['start_time']/60:.1f} 分",
                '窗口结束': f"{r['end_time']/60:.1f} 分",
                '时长': f"{r['duration']:.1f} 秒",
                '最大仰角': f"{np.rad2deg(r['max_elevation']):.1f}°",
                '优先级': r['priority'],
                '原因': r.get('reason', '未知')
            })

    if rejected_list:
        st.dataframe(rejected_list, use_container_width=True)
    else:
        st.success("所有窗口均已成功安排！")

with tab3:
    st.header("🌌 天空轨迹图")

    if show_pass:
        pass_station_idx = next(i for i, gs in enumerate(SAMPLE_GROUND_STATIONS) if gs['name'] == pass_station)
        gs_for_pass = ground_stations[pass_station_idx]

        station_windows = [w for w in all_windows if w['ground_station_name'] == pass_station]

        if station_windows:
            sat_names = sorted(set(w['satellite_name'] for w in station_windows))
            selected_sat = st.selectbox(
                "选择卫星",
                sat_names,
                key="sky_sat"
            )

            sat_windows = [w for w in station_windows if w['satellite_name'] == selected_sat]

            if sat_windows:
                window_idx = st.selectbox(
                    "选择过境次数",
                    list(range(len(sat_windows))),
                    format_func=lambda x: f"第 {x+1} 次过境 (开始: {sat_windows[x]['start_time']/60:.1f} 分)",
                    key="window_idx"
                )

                selected_window = sat_windows[window_idx]

                col1, col2 = st.columns(2)
                with col1:
                    st.metric("最大仰角", f"{np.rad2deg(selected_window['max_elevation']):.1f}°")
                with col2:
                    st.metric("过境时长", f"{selected_window['duration']:.1f} 秒")

                times = selected_window['time_series']['times']
                az = selected_window['time_series']['az']
                el = selected_window['time_series']['el']

                az_deg = np.rad2deg(az)
                el_deg = np.rad2deg(el)

                theta = az
                r = 90 - el_deg

                fig = go.Figure()

                fig.add_trace(go.Scatterpolar(
                    r=r,
                    theta=az_deg,
                    mode='lines+markers',
                    name=f"{selected_sat} 轨迹",
                    line=dict(color=station_colors.get(pass_station, '#4ECDC4'), width=3),
                    marker=dict(size=5)
                ))

                max_idx = np.argmax(el_deg)
                fig.add_trace(go.Scatterpolar(
                    r=[r[max_idx]],
                    theta=[az_deg[max_idx]],
                    mode='markers',
                    name='最大仰角点',
                    marker=dict(size=15, symbol='star', color='red')
                ))

                fig.update_layout(
                    polar=dict(
                        radialaxis=dict(
                            visible=True,
                            range=[0, 90 - min_elev_deg],
                            ticktext=[f"{90 - x}°" for x in range(0, int(90 - min_elev_deg) + 1, 15)],
                            tickvals=list(range(0, int(90 - min_elev_deg) + 1, 15))
                        ),
                        angularaxis=dict(
                            ticktext=['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'],
                            tickvals=[0, 45, 90, 135, 180, 225, 270, 315]
                        )
                    ),
                    showlegend=True,
                    height=600,
                    title=f"{selected_sat} {pass_station} 站第 {window_idx+1} 次过境天空轨迹"
                )

                st.plotly_chart(fig, use_container_width=True)

                fig2 = go.Figure()

                fig2.add_trace(go.Scatter(
                    x=times - times[0],
                    y=az_deg,
                    mode='lines',
                    name='方位角',
                    yaxis='y'
                ))

                fig2.add_trace(go.Scatter(
                    x=times - times[0],
                    y=el_deg,
                    mode='lines',
                    name='仰角',
                    yaxis='y2'
                ))

                fig2.update_layout(
                    xaxis_title='时间 (秒)',
                    yaxis=dict(
                        title='方位角 (°)',
                        titlefont=dict(color='#1f77b4'),
                        tickfont=dict(color='#1f77b4')
                    ),
                    yaxis2=dict(
                        title='仰角 (°)',
                        titlefont=dict(color='#ff7f0e'),
                        tickfont=dict(color='#ff7f0e'),
                        overlaying='y',
                        side='right'
                    ),
                    height=400,
                    title='方位角和仰角随时间变化'
                )

                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("该卫星在当前参数下无可见过境窗口")
        else:
            st.info("该地面站在当前时间范围内无可见过境窗口")
    else:
        st.info("请在侧边栏勾选「显示天空轨迹图」以查看此内容")

st.markdown("---")
st.caption("💡 提示: 修改侧边栏参数后将自动重新计算过境窗口和排程")
