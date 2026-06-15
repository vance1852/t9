import numpy as np


def calculate_slew_time(az1, el1, az2, el2, slew_time_per_degree):
    delta_az = np.rad2deg(abs(az2 - az1))
    delta_el = np.rad2deg(abs(el2 - el1))
    max_angle = max(delta_az, delta_el)
    return max_angle * slew_time_per_degree


def schedule_station(station_windows, ground_station, start_time, end_time):
    sorted_windows = sorted(
        station_windows,
        key=lambda w: (-w['priority'], -w['max_elevation'], w['start_time'])
    )

    scheduled_tasks = []
    rejected_windows = []
    time_busy = []

    for window in sorted_windows:
        min_dur = window['min_observation_duration']
        window_dur = window['duration']

        if window_dur < min_dur:
            rejected_windows.append({
                **window,
                'reason': '窗口时长小于最短观测要求'
            })
            continue

        slew_time_per_deg = ground_station['slew_time_per_degree']
        window_start = window['start_time']
        window_end = window['end_time']

        best_slot = None
        best_slot_priority = -1

        for task_start in np.arange(window_start, window_end - min_dur + 1, 1.0):
            task_end = task_start + min_dur
            if task_end > window_end:
                break

            conflict = False
            required_slew_start = 0
            required_slew_end = 0

            for scheduled in scheduled_tasks:
                if not (task_end <= scheduled['slew_start'] or task_start >= scheduled['task_end'] + scheduled['post_slew_end'] - scheduled['task_end']):
                    if task_start < scheduled['task_end'] and task_end > scheduled['task_start']:
                        conflict = True
                        break

            if conflict:
                continue

            prev_slew = 0
            next_slew = 0

            for scheduled in scheduled_tasks:
                if abs(scheduled['task_end'] - task_start) < 1e-6:
                    slew = calculate_slew_time(
                        scheduled['end_az'], scheduled['end_el'],
                        window['start_az'], window['max_elevation'],
                        slew_time_per_deg
                    )
                    prev_slew = max(prev_slew, slew)
                if abs(scheduled['task_start'] - task_end) < 1e-6:
                    slew = calculate_slew_time(
                        window['end_az'], window['max_elevation'],
                        scheduled['start_az'], scheduled['start_el'],
                        slew_time_per_deg
                    )
                    next_slew = max(next_slew, slew)

            if task_start - prev_slew < start_time:
                continue

            slot_score = window['priority'] * 1000 + (window_end - task_start)

            if slot_score > best_slot_priority:
                best_slot_priority = slot_score
                best_slot = {
                    'task_start': task_start,
                    'task_end': task_end,
                    'pre_slew': prev_slew,
                    'post_slew': next_slew
                }

        if best_slot is not None:
            task = {
                **window,
                'task_start': best_slot['task_start'],
                'task_end': best_slot['task_end'],
                'slew_start': best_slot['task_start'] - best_slot['pre_slew'],
                'post_slew_end': best_slot['task_end'] + best_slot['post_slew'],
                'pre_slew_time': best_slot['pre_slew'],
                'post_slew_time': best_slot['post_slew'],
                'start_el': window['max_elevation'],
                'end_el': window['max_elevation'],
                'scheduled': True
            }
            scheduled_tasks.append(task)
        else:
            rejected_windows.append({
                **window,
                'reason': '与已排任务时间冲突或无法安排转向时间'
            })

    scheduled_tasks.sort(key=lambda t: t['task_start'])
    return scheduled_tasks, rejected_windows


def schedule_all_stations(all_windows, ground_stations, start_time, end_time):
    from visibility import group_windows_by_station

    windows_by_station = group_windows_by_station(all_windows)
    all_scheduled = {}
    all_rejected = {}

    for gs in ground_stations:
        gs_name = gs['name']
        station_windows = windows_by_station.get(gs_name, [])
        scheduled, rejected = schedule_station(station_windows, gs, start_time, end_time)
        all_scheduled[gs_name] = scheduled
        all_rejected[gs_name] = rejected

    return all_scheduled, all_rejected


def calculate_utilization(scheduled_tasks, start_time, end_time):
    total_duration = end_time - start_time
    scheduled_duration = sum(t['task_end'] - t['task_start'] for t in scheduled_tasks)
    slew_duration = sum(t['pre_slew_time'] + t['post_slew_time'] for t in scheduled_tasks)
    utilization = (scheduled_duration / total_duration) * 100 if total_duration > 0 else 0
    return {
        'total_duration': total_duration,
        'scheduled_duration': scheduled_duration,
        'slew_duration': slew_duration,
        'utilization_percent': utilization
    }


def generate_summary(all_scheduled, all_rejected, all_windows, ground_stations, start_time, end_time):
    summary = {
        'total_windows': len(all_windows),
        'scheduled_count': sum(len(v) for v in all_scheduled.values()),
        'rejected_count': sum(len(v) for v in all_rejected.values()),
        'by_station': {},
        'by_satellite': {}
    }

    for w in all_windows:
        sat_name = w['satellite_name']
        if sat_name not in summary['by_satellite']:
            summary['by_satellite'][sat_name] = {'scheduled': 0, 'rejected': 0, 'total': 0}
        summary['by_satellite'][sat_name]['total'] += 1

    for gs in ground_stations:
        gs_name = gs['name']
        scheduled = all_scheduled.get(gs_name, [])
        rejected = all_rejected.get(gs_name, [])
        util = calculate_utilization(scheduled, start_time, end_time)

        summary['by_station'][gs_name] = {
            'scheduled': len(scheduled),
            'rejected': len(rejected),
            'utilization': util
        }

    for gs_name, tasks in all_scheduled.items():
        for t in tasks:
            sat_name = t['satellite_name']
            if sat_name not in summary['by_satellite']:
                summary['by_satellite'][sat_name] = {'scheduled': 0, 'rejected': 0, 'total': 0}
            summary['by_satellite'][sat_name]['scheduled'] += 1

    for gs_name, rejects in all_rejected.items():
        for r in rejects:
            sat_name = r['satellite_name']
            if sat_name not in summary['by_satellite']:
                summary['by_satellite'][sat_name] = {'scheduled': 0, 'rejected': 0, 'total': 0}
            summary['by_satellite'][sat_name]['rejected'] += 1

    return summary
