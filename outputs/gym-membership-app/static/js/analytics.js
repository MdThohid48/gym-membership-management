const chartPalette = ['#2f5bff', '#1e6b4e', '#d39432', '#7a63b5', '#a3382e'];

function renderChart(id, type, rows, isCurrency = false) {
  const canvas = document.getElementById(id);
  if (!canvas) return;
  const isCircular = type === 'pie' || type === 'doughnut';

  new Chart(canvas, {
    type,
    data: {
      labels: rows.map((row) => row.label),
      datasets: [
        {
          data: rows.map((row) => Number(row.value) || 0),
          backgroundColor: isCircular ? chartPalette : type === 'bar' ? '#2f5bff' : '#2f5bff',
          borderColor: isCircular ? '#ffffff' : '#2f5bff',
          borderWidth: isCircular ? 2 : 2,
          borderRadius: type === 'bar' ? 6 : 0,
          tension: 0.35,
          fill: type === 'line' ? { target: 'origin', above: 'rgba(47, 91, 255, 0.09)' } : false,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: isCircular, position: 'bottom' },
        tooltip: {
          callbacks: {
            label(context) {
              const val = context.parsed?.y ?? context.parsed;
              if (isCurrency && typeof val === 'number') {
                return ` ₹${val.toLocaleString('en-IN')}`;
              }
              return ` ${val}`;
            },
          },
        },
      },
      scales: isCircular
        ? {}
        : {
            y: {
              beginAtZero: true,
              grid: { color: '#efede6' },
              ticks: isCurrency
                ? {
                    callback(value) {
                      return '₹' + Number(value).toLocaleString('en-IN');
                    },
                  }
                : {},
            },
            x: { grid: { display: false } },
          },
    },
  });
}

function fillActivityList(id, rows, emptyMessage) {
  const list = document.getElementById(id);
  if (!list) return;
  list.replaceChildren();
  if (!rows || !rows.length) {
    const empty = document.createElement('small');
    empty.className = 'muted';
    empty.textContent = emptyMessage;
    list.append(empty);
    return;
  }
  rows.forEach((item) => {
    const line = document.createElement('div');
    line.className = 'report-line';
    const name = document.createElement('span');
    name.textContent = item.full_name;
    const count = document.createElement('b');
    count.textContent = `${item.visits} visits`;
    line.append(name, count);
    list.append(line);
  });
}

fetch('/api/analytics')
  .then((response) => {
    if (!response.ok) throw new Error('Analytics request failed');
    return response.json();
  })
  .then((data) => {
    renderChart('attendanceChart', 'line', data.attendance || []);
    renderChart('revenueChart', 'bar', data.revenue || [], true);
    renderChart('plansChart', 'pie', data.plans || []);
    renderChart('statusChart', 'doughnut', data.status || []);
    document.getElementById('popularPlan').textContent = data.popular?.plan_name || 'No memberships yet';
    document.getElementById('monthlyAttendance').textContent = data.monthly_attendance ?? 0;
    fillActivityList('activeList', data.most_active, 'No attendance data yet.');
    fillActivityList('lowList', data.low_attendance, 'No low-attendance members.');
    document.getElementById('analyticsState').hidden = true;
  })
  .catch(() => {
    const state = document.getElementById('analyticsState');
    state.textContent = 'Analytics could not load. Check your MySQL connection and try refreshing.';
    state.classList.add('analytics-error');
  });
