// Настройки всего приложения Angular.

import { ApplicationConfig, provideZoneChangeDetection } from '@angular/core';
import { TitleStrategy, provideRouter, withComponentInputBinding } from '@angular/router';
import { provideHttpClient, withInterceptors } from '@angular/common/http';

import { routes } from './app.routes';
import { sessionInterceptor } from './session.interceptor';
import { ShopTitleStrategy } from './services/language.service';

export const appConfig: ApplicationConfig = {
  providers: [
    provideZoneChangeDetection({ eventCoalescing: true }),
    provideRouter(routes, withComponentInputBinding()), // :id из адреса попадает в input()
    provideHttpClient(withInterceptors([sessionInterceptor])), // запросы к Django; 401 с токеном -> проверка сессии
    { provide: TitleStrategy, useClass: ShopTitleStrategy }, // заголовок вкладки на выбранном языке
  ],
};
