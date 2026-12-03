// Охранники маршрутов (Angular Router: CanActivateFn).
// accountGuard: личный кабинет только для тех, кто вошёл — иначе отправляем на /login.
// toAccount: старые адреса (/my-orders, /wishlist...) у вошедшего пользователя ведут в кабинет.

import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from './services/auth.service';

export const accountGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  return auth.user() ? true : inject(Router).createUrlTree(['/login']);
};

export function toAccount(section: string): CanActivateFn {
  return () => {
    const auth = inject(AuthService);
    return auth.user() ? inject(Router).createUrlTree(['/account', section]) : true;
  };
}

// Первая страница-приглашение (/welcome): гость видит её один раз за визит, вошедший — никогда.
const WELCOME_KEY = 'bookshop_welcome_seen';

export function markWelcomeSeen(): void {
  try { sessionStorage.setItem(WELCOME_KEY, '1'); } catch { /* хранилище недоступно — просто покажем ещё раз */ }
}

function welcomeSeen(): boolean {
  try { return sessionStorage.getItem(WELCOME_KEY) === '1'; } catch { return true; }
}

// На главной: гость, который ещё не видел приглашение, сначала попадает на /welcome
export const welcomeGuard: CanActivateFn = () => {
  if (inject(AuthService).user() || welcomeSeen()) return true;
  return inject(Router).createUrlTree(['/welcome']);
};

// Сама страница /welcome: вошедшему она не нужна
export const guestOnly: CanActivateFn = () =>
  inject(AuthService).user() ? inject(Router).createUrlTree(['/']) : true;
