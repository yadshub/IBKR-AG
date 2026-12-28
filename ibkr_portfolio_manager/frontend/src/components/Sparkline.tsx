import React from 'react';

interface SparklineProps {
  data?: number[];
  color?: string;
  width?: number;
  height?: number;
}

export const Sparkline: React.FC<SparklineProps> = ({
  data,
  color = '#6DD58C',
  width = 104,
  height = 28,
}) => {
  if (!data || data.length < 2) {
    return (
      <span style={{ opacity: 0.45, fontSize: '0.75rem' }} aria-label="No trend data">
        —
      </span>
    );
  }

  const nums = data.map((v) => Number(v)).filter((v) => Number.isFinite(v));
  if (nums.length < 2) {
    return <span style={{ opacity: 0.45, fontSize: '0.75rem' }}>—</span>;
  }

  const min = Math.min(...nums);
  const max = Math.max(...nums);
  const range = max - min || 1;
  const pad = 2;

  const points = nums
    .map((val, idx) => {
      const x = pad + (idx / (nums.length - 1)) * (width - pad * 2);
      const y = height - pad - ((val - min) / range) * (height - pad * 2);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');

  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label="30-day trend sparkline"
      style={{ display: 'block', margin: '0 auto' }}
    >
      <polyline
        fill="none"
        stroke={color}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        points={points}
      />
    </svg>
  );
};
