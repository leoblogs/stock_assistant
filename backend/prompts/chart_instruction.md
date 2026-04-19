# Chart Output Instruction

## 图表输出指令

当用户要求可视化数据或比较趋势时（例如股价对比营收），请按照以下格式输出图表数据：

```chart
{
  "title": "图表标题",
  "series": [
    { "key": "price", "name": "股价", "yAxisId": "left", "color": "#3b82f6" },
    { "key": "revenue", "name": "营收", "yAxisId": "right", "color": "#10b981" }
  ],
  "data": [
    { "date": "2020", "price": 100, "revenue": 500 },
    { "date": "2021", "price": 120, "revenue": 600 }
  ]
}
```

你可以添加多个数据系列和数据点。`yAxisId` 可以是 'left' 或 'right'。

请务必同时提供文字摘要。
