"use client";

import { useMemo, useState } from "react";

import { APP_COPY, type AppLang } from "@/lib/i18n";
import type { MarketCurveResponse } from "@/lib/types";

export type MarketCurveRange = "1d" | "5d" | "1mo" | "3mo" | "6mo" | "1y" | "max";

type MarketCurvePanelProps = {
  curve: MarketCurveResponse | null;
  loading: boolean;
  error: string | null;
  lang: AppLang;
  focusedSymbol: string | null;
  focusedCompany: string | null;
  selectedRange: MarketCurveRange;
  onSelectRange: (range: MarketCurveRange) => void;
};

type ChartPoint = {
  x: number;
  y: number;
};

type PriceTick = {
  value: number;
  y: number;
};

const RANGE_OPTIONS: MarketCurveRange[] = ["1d", "5d", "1mo", "3mo", "6mo", "1y", "max"];

const CHART_WIDTH = 960;
const CHART_HEIGHT = 340;
const CHART_MARGIN = {
  top: 20,
  right: 24,
  bottom: 42,
  left: 72
};

function clamp(value: number, min: number, max: number): number {
  if (value < min) {
    return min;
  }
  if (value > max) {
    return max;
  }
  return value;
}

function formatDayMonthYear(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "--";
  }

  const day = String(date.getUTCDate()).padStart(2, "0");
  const month = String(date.getUTCMonth() + 1).padStart(2, "0");
  const year = date.getUTCFullYear();
  return `${day}/${month}/${year}`;
}

function formatPrice(value: number): string {
  if (!Number.isFinite(value)) {
    return "--";
  }
  return value.toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  });
}

function toChartPoints(values: number[], min: number, max: number): ChartPoint[] {
  if (values.length === 0) {
    return [];
  }

  const range = max - min || 1;
  const plotWidth = CHART_WIDTH - CHART_MARGIN.left - CHART_MARGIN.right;
  const plotHeight = CHART_HEIGHT - CHART_MARGIN.top - CHART_MARGIN.bottom;

  return values.map((value, index) => ({
    x: CHART_MARGIN.left + (index / Math.max(values.length - 1, 1)) * plotWidth,
    y: CHART_MARGIN.top + ((max - value) / range) * plotHeight
  }));
}

function buildLinePath(points: ChartPoint[]): string {
  if (points.length === 0) {
    return "";
  }
  return points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`).join(" ");
}

function buildAreaPath(points: ChartPoint[]): string {
  if (points.length === 0) {
    return "";
  }
  const baselineY = CHART_HEIGHT - CHART_MARGIN.bottom;
  const first = points[0];
  const last = points[points.length - 1];
  return `${buildLinePath(points)} L ${last.x} ${baselineY} L ${first.x} ${baselineY} Z`;
}

function buildPriceTicks(min: number, max: number, count: number): PriceTick[] {
  const safeCount = Math.max(count, 2);
  const range = max - min || 1;
  const plotHeight = CHART_HEIGHT - CHART_MARGIN.top - CHART_MARGIN.bottom;
  const ticks: PriceTick[] = [];

  for (let idx = 0; idx < safeCount; idx += 1) {
    const ratio = idx / (safeCount - 1);
    const value = max - ratio * range;
    const y = CHART_MARGIN.top + ratio * plotHeight;
    ticks.push({ value, y });
  }

  return ticks;
}

function buildTimeTickIndexes(totalPoints: number): number[] {
  if (totalPoints <= 0) {
    return [];
  }
  if (totalPoints === 1) {
    return [0];
  }
  const last = totalPoints - 1;
  return Array.from(
    new Set([0, Math.floor(last * 0.25), Math.floor(last * 0.5), Math.floor(last * 0.75), last])
  ).sort((a, b) => a - b);
}

function rangeLabel(
  range: MarketCurveRange,
  allTimeLabel: string,
  dailyLabel: string
): string {
  if (range === "1d") {
    return dailyLabel;
  }
  if (range === "max") {
    return allTimeLabel;
  }
  return range.toUpperCase();
}

export default function MarketCurvePanel({
  curve,
  loading,
  error,
  lang,
  focusedSymbol,
  focusedCompany,
  selectedRange,
  onSelectRange
}: MarketCurvePanelProps) {
  const copy = APP_COPY[lang];
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);
  const hasFocusedCompany = Boolean(focusedSymbol);

  const closeValues = curve?.points.map((point) => point.close) ?? [];
  const curvePoints = curve?.points ?? [];

  const minPrice = closeValues.length > 0 ? Math.min(...closeValues) : 0;
  const maxPrice = closeValues.length > 0 ? Math.max(...closeValues) : 0;
  const chartPoints = toChartPoints(closeValues, minPrice, maxPrice);
  const linePath = buildLinePath(chartPoints);
  const areaPath = buildAreaPath(chartPoints);

  const firstPoint = curvePoints.length > 0 ? curvePoints[0] : null;
  const lastPoint = curvePoints.length > 0 ? curvePoints[curvePoints.length - 1] : null;
  const latestPrice = lastPoint?.close ?? 0;
  const firstPrice = firstPoint?.close ?? 0;
  const absoluteChange = latestPrice - firstPrice;
  const isUp = absoluteChange >= 0;

  const asOfLabel = curve ? formatDayMonthYear(curve.as_of) : "--";
  const firstDateLabel = firstPoint ? formatDayMonthYear(firstPoint.timestamp) : "--";
  const lastDateLabel = lastPoint ? formatDayMonthYear(lastPoint.timestamp) : "--";

  const priceTicks = useMemo(() => buildPriceTicks(minPrice, maxPrice, 5), [minPrice, maxPrice]);
  const timeTickIndexes = useMemo(() => buildTimeTickIndexes(chartPoints.length), [chartPoints.length]);

  const activeIndex =
    hoveredIndex !== null && hoveredIndex >= 0 && hoveredIndex < chartPoints.length ? hoveredIndex : null;
  const activePoint = activeIndex !== null ? chartPoints[activeIndex] : null;
  const activeValue = activeIndex !== null ? curvePoints[activeIndex] : null;

  const onChartMouseMove = (event: React.MouseEvent<SVGSVGElement>) => {
    if (chartPoints.length < 2) {
      setHoveredIndex(null);
      return;
    }

    const rect = event.currentTarget.getBoundingClientRect();
    if (rect.width <= 0) {
      return;
    }

    const pointerX = event.clientX - rect.left;
    const svgX = (pointerX / rect.width) * CHART_WIDTH;
    const plotWidth = CHART_WIDTH - CHART_MARGIN.left - CHART_MARGIN.right;
    const ratio = clamp((svgX - CHART_MARGIN.left) / plotWidth, 0, 1);
    const index = Math.round(ratio * (chartPoints.length - 1));
    setHoveredIndex(index);
  };

  const onChartMouseLeave = () => {
    setHoveredIndex(null);
  };

  let tooltipX = 0;
  let tooltipY = 0;
  const tooltipWidth = 168;
  const tooltipHeight = 56;
  if (activePoint) {
    const maxTooltipX = CHART_WIDTH - CHART_MARGIN.right - tooltipWidth;
    tooltipX = clamp(activePoint.x + 12, CHART_MARGIN.left + 6, maxTooltipX);

    const preferredY = activePoint.y - tooltipHeight - 10;
    const minTooltipY = CHART_MARGIN.top + 6;
    const maxTooltipY = CHART_HEIGHT - CHART_MARGIN.bottom - tooltipHeight - 6;
    tooltipY = clamp(preferredY, minTooltipY, maxTooltipY);
  }

  return (
    <section className="rounded-[1.75rem] bg-white/72 p-6 shadow-[0_18px_42px_-30px_rgba(25,10,70,0.2)]">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.marketCurveTitle}</p>
          <h3 className="mt-1 font-display text-2xl font-semibold text-slate-900">
            {focusedCompany ?? copy.marketFocusLabel}
          </h3>
          <p className="mt-1 text-sm text-slate-600">{focusedSymbol ?? "-"}</p>
          {curve ? (
            <p className="mt-2 text-xs text-slate-500">
              {copy.marketCurveRange}: {firstDateLabel} - {lastDateLabel}
            </p>
          ) : null}
        </div>

        <div className="text-right">
          <p className={`text-3xl font-semibold ${isUp ? "text-emerald-700" : "text-rose-700"}`}>
            {curve ? formatPrice(latestPrice) : "--"}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {copy.marketDayChange}: {curve ? `${absoluteChange >= 0 ? "+" : ""}${formatPrice(absoluteChange)}` : "--"}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {copy.marketCurveSource}: {curve?.source ?? "n/a"} | {copy.marketCurveAsOf}: {asOfLabel}
          </p>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        {RANGE_OPTIONS.map((rangeOption) => (
          <button
            key={rangeOption}
            type="button"
            onClick={() => onSelectRange(rangeOption)}
            disabled={!hasFocusedCompany}
            className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${
              selectedRange === rangeOption ? "bg-slate-900 text-white" : "bg-white text-slate-700"
            } ${!hasFocusedCompany ? "cursor-not-allowed opacity-50" : ""}`}
          >
            {rangeLabel(rangeOption, copy.marketRangeAllTime, copy.marketRangeDaily)}
          </button>
        ))}
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.marketLatestPrice}</p>
          <p className="mt-1 text-sm font-semibold text-slate-900">{curve ? formatPrice(latestPrice) : "--"}</p>
        </div>
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.marketDayChange}</p>
          <p className={`mt-1 text-sm font-semibold ${isUp ? "text-emerald-700" : "text-rose-700"}`}>
            {curve ? `${curve.change_percent >= 0 ? "+" : ""}${curve.change_percent.toFixed(2)}%` : "--"}
          </p>
        </div>
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.marketHigh}</p>
          <p className="mt-1 text-sm font-semibold text-slate-900">{curve ? formatPrice(maxPrice) : "--"}</p>
        </div>
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.marketLow}</p>
          <p className="mt-1 text-sm font-semibold text-slate-900">{curve ? formatPrice(minPrice) : "--"}</p>
        </div>
      </div>

      <div className="mt-4 rounded-2xl bg-slate-50/85 p-3">
        {loading ? (
          <div className="skeleton-strip h-64 w-full" />
        ) : !hasFocusedCompany ? (
          <p className="py-16 text-center text-sm text-slate-600">{copy.marketCurveNoCompany}</p>
        ) : error ? (
          <p className="py-16 text-center text-sm text-slate-600">{copy.marketCurveNoData}</p>
        ) : chartPoints.length < 2 ? (
          <p className="py-16 text-center text-sm text-slate-600">{copy.marketCurveNoData}</p>
        ) : (
          <svg
            viewBox={`0 0 ${CHART_WIDTH} ${CHART_HEIGHT}`}
            className="h-64 w-full"
            role="img"
            aria-label="Market curve"
            onMouseMove={onChartMouseMove}
            onMouseLeave={onChartMouseLeave}
          >
            <rect x="0" y="0" width={CHART_WIDTH} height={CHART_HEIGHT} fill="transparent" />

            {priceTicks.map((tick) => (
              <g key={`price-grid-${tick.y.toFixed(2)}`}>
                <line
                  x1={CHART_MARGIN.left}
                  y1={tick.y}
                  x2={CHART_WIDTH - CHART_MARGIN.right}
                  y2={tick.y}
                  stroke="rgba(148, 163, 184, 0.28)"
                  strokeWidth="1"
                />
                <text
                  x={CHART_MARGIN.left - 8}
                  y={tick.y + 4}
                  textAnchor="end"
                  className="fill-slate-500 text-[11px]"
                >
                  {formatPrice(tick.value)}
                </text>
              </g>
            ))}

            {timeTickIndexes.map((index) => {
              const point = chartPoints[index];
              return (
                <line
                  key={`time-grid-${index}`}
                  x1={point.x}
                  y1={CHART_MARGIN.top}
                  x2={point.x}
                  y2={CHART_HEIGHT - CHART_MARGIN.bottom}
                  stroke="rgba(148, 163, 184, 0.18)"
                  strokeWidth="1"
                />
              );
            })}

            <line
              x1={CHART_MARGIN.left}
              y1={CHART_MARGIN.top}
              x2={CHART_MARGIN.left}
              y2={CHART_HEIGHT - CHART_MARGIN.bottom}
              stroke="rgba(100, 116, 139, 0.7)"
              strokeWidth="1.2"
            />
            <line
              x1={CHART_MARGIN.left}
              y1={CHART_HEIGHT - CHART_MARGIN.bottom}
              x2={CHART_WIDTH - CHART_MARGIN.right}
              y2={CHART_HEIGHT - CHART_MARGIN.bottom}
              stroke="rgba(100, 116, 139, 0.7)"
              strokeWidth="1.2"
            />

            <path d={areaPath} fill="rgba(99, 102, 241, 0.12)" />
            <path
              d={linePath}
              fill="none"
              stroke={isUp ? "#0f766e" : "#be123c"}
              strokeWidth="3"
              strokeLinecap="round"
              strokeLinejoin="round"
            />

            {activePoint && activeValue ? (
              <>
                <line
                  x1={activePoint.x}
                  y1={CHART_MARGIN.top}
                  x2={activePoint.x}
                  y2={CHART_HEIGHT - CHART_MARGIN.bottom}
                  stroke="rgba(30, 41, 59, 0.45)"
                  strokeWidth="1.1"
                  strokeDasharray="4 4"
                />
                <line
                  x1={CHART_MARGIN.left}
                  y1={activePoint.y}
                  x2={CHART_WIDTH - CHART_MARGIN.right}
                  y2={activePoint.y}
                  stroke="rgba(30, 41, 59, 0.3)"
                  strokeWidth="1"
                  strokeDasharray="3 5"
                />
                <circle cx={activePoint.x} cy={activePoint.y} r="4.8" fill={isUp ? "#0f766e" : "#be123c"} />
                <g>
                  <rect
                    x={tooltipX}
                    y={tooltipY}
                    width={tooltipWidth}
                    height={tooltipHeight}
                    rx="8"
                    fill="rgba(255,255,255,0.95)"
                    stroke="rgba(148,163,184,0.45)"
                    strokeWidth="1"
                  />
                  <text x={tooltipX + 10} y={tooltipY + 22} className="fill-slate-900 text-[11px] font-semibold">
                    {formatDayMonthYear(activeValue.timestamp)}
                  </text>
                  <text x={tooltipX + 10} y={tooltipY + 40} className="fill-slate-600 text-[11px]">
                    {copy.marketLatestPrice}: {formatPrice(activeValue.close)}
                  </text>
                </g>
              </>
            ) : null}

            {timeTickIndexes.map((index) => {
              const point = chartPoints[index];
              const label = formatDayMonthYear(curvePoints[index].timestamp);
              return (
                <text
                  key={`x-label-${index}`}
                  x={point.x}
                  y={CHART_HEIGHT - CHART_MARGIN.bottom + 20}
                  textAnchor="middle"
                  className="fill-slate-500 text-[11px]"
                >
                  {label}
                </text>
              );
            })}

            <text
              x={(CHART_MARGIN.left + CHART_WIDTH - CHART_MARGIN.right) / 2}
              y={CHART_HEIGHT - 6}
              textAnchor="middle"
              className="fill-slate-500 text-[11px]"
            >
              {copy.marketAxisDate}
            </text>
            <text
              x={16}
              y={(CHART_MARGIN.top + CHART_HEIGHT - CHART_MARGIN.bottom) / 2}
              transform={`rotate(-90 16 ${(CHART_MARGIN.top + CHART_HEIGHT - CHART_MARGIN.bottom) / 2})`}
              textAnchor="middle"
              className="fill-slate-500 text-[11px]"
            >
              {copy.marketAxisPrice}
            </text>
          </svg>
        )}
      </div>
    </section>
  );
}
