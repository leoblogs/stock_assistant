import React from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';

const StockChart = ({ data, series, title }) => {
  // 验证数据
  if (!data || !Array.isArray(data) || data.length === 0) {
    console.warn('StockChart: Invalid or empty data');
    return null;
  }

  // 确保 series 存在
  const safeSeries = series || [];
  if (safeSeries.length === 0) {
    console.warn('StockChart: No series defined');
    return null;
  }

  try {
    return (
      <div className="bg-white p-4 rounded-xl shadow-sm border mt-4 w-full">
        {title && <h3 className="text-lg font-bold mb-4 text-gray-700">{title}</h3>}
        <div className="h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f0f0f0" />
              <XAxis 
                dataKey="date" 
                axisLine={false}
                tickLine={false}
                tick={{ fill: '#9ca3af', fontSize: 12 }}
              />
              <YAxis 
                yAxisId="left"
                axisLine={false}
                tickLine={false}
                tick={{ fill: '#9ca3af', fontSize: 12 }}
                domain={['auto', 'auto']}
              />
              <YAxis 
                yAxisId="right" 
                orientation="right"
                axisLine={false}
                tickLine={false}
                tick={{ fill: '#9ca3af', fontSize: 12 }}
                domain={['auto', 'auto']}
              />
              <Tooltip 
                contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
              />
              <Legend verticalAlign="top" height={36}/>
              {safeSeries.map((s, i) => (
                <Line
                  key={s.key || `series-${i}`}
                  yAxisId={s.yAxisId || 'left'}
                  type="monotone"
                  dataKey={s.key}
                  name={s.name || s.key}
                  stroke={s.color || (i === 0 ? '#3b82f6' : '#10b981')}
                  strokeWidth={2}
                  dot={{ r: 4, strokeWidth: 2 }}
                  activeDot={{ r: 6 }}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    );
  } catch (e) {
    console.error('StockChart rendering error:', e);
    return (
      <div className="bg-yellow-50 border border-yellow-200 p-4 rounded-xl mt-4">
        <p className="text-yellow-700">图表渲染失败</p>
      </div>
    );
  }
};

export default StockChart;
