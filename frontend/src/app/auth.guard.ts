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

// Панель сотрудника. Это только удобство: данные защищает Django, он проверяет роль сам
export const staffGuard: CanActivateFn = () => {
  const user = inject(AuthService).user();
  return user?.role ? true : inject(Router).createUrlTree([user ? '/account' : '/login']);
};

export function toAccount(section: string): CanActivateFn {
  return () => {
    const auth = inject(AuthService);
    return auth.user() ? inject(Router).createUrlTree(['/account', section]) : true;
  };
}

// Первая страница-приглашение (/welcome): кто бы ни открыл сайт (гость или вошедший),
// первой он видит книгу. Переходы на главную внутри сайта (Top rated, «Continue as guest») книгу не показывают.
export const welcomeGuard: CanActivateFn = () => {
  const router = inject(Router);
  // router.navigated = false только при самом первом открытии сайта (или перезагрузке страницы)
  return router.navigated ? true : router.createUrlTree(['/welcome']);
};
