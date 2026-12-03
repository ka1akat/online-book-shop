// ThemeService — светлая / тёмная тема сайта.
// Тема хранится в атрибуте <html data-theme="dark">, а все цвета в styles.css берутся из CSS-переменных,
// поэтому переключение — это смена одного атрибута. Выбор запоминается в localStorage.
// При первом заходе берём тему из настроек телефона/компьютера (prefers-color-scheme).

import { Injectable, signal } from '@angular/core';

export type Theme = 'light' | 'dark';

@Injectable({ providedIn: 'root' })
export class ThemeService {
  private storageKey = 'bookshop_theme';
  current = signal<Theme>(this.initialTheme());

  constructor() {
    this.apply(this.current());
  }

  toggle(): void {
    const next: Theme = this.current() === 'dark' ? 'light' : 'dark';
    this.current.set(next);
    this.apply(next);
    try {
      localStorage.setItem(this.storageKey, next);
    } catch {
      /* приватный режим браузера: просто не запоминаем */
    }
  }

  private initialTheme(): Theme {
    try {
      const saved = localStorage.getItem(this.storageKey);
      if (saved === 'light' || saved === 'dark') return saved;
    } catch {
      /* нет доступа к localStorage */
    }
    return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  private apply(theme: Theme): void {
    document.documentElement.dataset['theme'] = theme;
  }
}
