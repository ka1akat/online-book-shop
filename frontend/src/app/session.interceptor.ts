// Если на запрос с токеном сервер ответил 401, проверяем, действует ли токен вообще.
// Сам ответ 401 ещё не значит «сессия истекла»: например, адреса другой почты тоже дают 401.
// Поэтому решение принимает SessionService после отдельного запроса /api/session/.

import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';
import { SessionService } from './services/session.service';

export const sessionInterceptor: HttpInterceptorFn = (req, next) => {
  const session = inject(SessionService);
  return next(req).pipe(
    catchError((err) => {
      if (err?.status === 401 && req.headers.get('Authorization')?.startsWith('Bearer ')) session.verify();
      return throwError(() => err);
    }),
  );
};
