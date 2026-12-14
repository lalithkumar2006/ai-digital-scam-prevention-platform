import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import type { Classification } from '@/types/api';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return 'Never';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

export function getClassificationTheme(classification: Classification | string) {
  switch (classification) {
    case 'Malicious':
      return {
        badge: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
        ring: 'text-rose-400 stroke-rose-500',
        glow: 'shadow-[0_0_24px_-6px_rgba(244,63,94,0.45)]',
        bar: 'bg-rose-500',
      };
    case 'Suspicious':
      return {
        badge: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
        ring: 'text-amber-400 stroke-amber-500',
        glow: 'shadow-[0_0_24px_-6px_rgba(245,158,11,0.4)]',
        bar: 'bg-amber-500',
      };
    default:
      return {
        badge: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
        ring: 'text-emerald-400 stroke-emerald-500',
        glow: 'shadow-[0_0_24px_-6px_rgba(16,185,129,0.35)]',
        bar: 'bg-emerald-500',
      };
  }
}

export function extractErrorMessage(err: unknown, fallback = 'Request failed'): string {
  if (typeof err === 'object' && err !== null) {
    const anyErr = err as {
      response?: { data?: { detail?: unknown; message?: string } };
      message?: string;
    };
    const detail = anyErr.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((d: { msg?: string }) => d.msg || JSON.stringify(d)).join('; ');
    }
    if (anyErr.response?.data?.message) return anyErr.response.data.message;
    if (anyErr.message) return anyErr.message;
  }
  return fallback;
}
