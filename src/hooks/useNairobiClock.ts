import { useEffect, useState } from 'react';
import { todayIsoDate } from '../api/client';

export const NAIROBI_TIME_ZONE = 'Africa/Nairobi';
export const ON_TIME_START_MINUTES = 8 * 60;
export const ON_TIME_END_MINUTES = 8 * 60 + 30;

export function useNairobiClock(refreshIntervalMs = 1000): Date {
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), refreshIntervalMs);
    return () => window.clearInterval(timer);
  }, [refreshIntervalMs]);

  return now;
}

export function todayInNairobi(now = new Date()): string {
  return todayIsoDate(now);
}

export function nairobiMinutesInDay(now: Date): number {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: NAIROBI_TIME_ZONE,
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(now);
  const hour = Number(parts.find((item) => item.type === 'hour')?.value ?? 0);
  const minute = Number(parts.find((item) => item.type === 'minute')?.value ?? 0);
  return hour * 60 + minute;
}

export function nairobiGreeting(now: Date): string {
  const hour = Math.floor(nairobiMinutesInDay(now) / 60);
  if (hour >= 5 && hour < 12) return 'Good morning';
  if (hour >= 12 && hour < 18) return 'Good afternoon';
  return 'Good evening';
}

export function formatNairobiTime(value: string | Date, includeSeconds = false): string {
  const date = value instanceof Date ? value : new Date(value);
  if (!Number.isFinite(date.getTime())) return '—';
  return date.toLocaleTimeString('en-KE', {
    timeZone: NAIROBI_TIME_ZONE,
    hour: '2-digit',
    minute: '2-digit',
    ...(includeSeconds ? { second: '2-digit' } : {}),
    hourCycle: 'h23',
  });
}

export function arrivalOffsetMinutes(clockIn: string): number {
  const date = new Date(clockIn);
  if (!Number.isFinite(date.getTime())) return 0;
  const minutes = nairobiMinutesInDay(date);
  if (minutes < ON_TIME_START_MINUTES) return minutes - ON_TIME_START_MINUTES;
  if (minutes <= ON_TIME_END_MINUTES) return 0;
  return minutes - ON_TIME_END_MINUTES;
}

export function arrivalLabel(clockIn: string): string {
  const offset = arrivalOffsetMinutes(clockIn);
  if (offset === 0) return 'On time';
  const minutes = Math.abs(offset);
  const hours = Math.floor(minutes / 60);
  const remainder = minutes % 60;
  const duration = [hours ? `${hours} h` : '', remainder ? `${remainder} min` : ''].filter(Boolean).join(' ');
  return `${offset < 0 ? 'Early' : 'Late'} ${duration}`;
}

export function attendanceDurationMinutes(clockIn: string, clockOut: string, workDate: string, now: Date): number {
  const started = new Date(clockIn).getTime();
  const cutoff = new Date(`${workDate}T22:00:00+03:00`).getTime();
  const ended = clockOut ? new Date(clockOut).getTime() : Math.min(now.getTime(), cutoff);
  if (!Number.isFinite(started) || !Number.isFinite(ended) || ended < started) return 0;
  return Math.floor((ended - started) / 60000);
}

export function formatAttendanceDuration(totalMinutes: number): string {
  const safeMinutes = Number.isFinite(totalMinutes) ? Math.max(0, Math.floor(totalMinutes)) : 0;
  const hours = Math.floor(safeMinutes / 60);
  const minutes = safeMinutes % 60;
  return `${hours} h ${minutes} min`;
}

export function formatAttendanceTime(clockIn: string, clockOut: string, workDate: string, now: Date): string {
  return formatAttendanceDuration(attendanceDurationMinutes(clockIn, clockOut, workDate, now));
}
