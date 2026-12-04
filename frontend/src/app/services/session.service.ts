// SessionService проверяет, действует ли ещё вход (токен) на сервере.
// Сайт хранит «кто вошёл» в браузере, но сервер может перестать принимать токен:
// прошло 7 дней, сменили пароль или токен выдан старой версией сайта.
// Тогда сайт выходит из аккаунта и открывает страницу входа с сообщением «Сессия истекла».

import { Injectable, inject } from '@angular/core';
import { HttpBackend, HttpClient, HttpHeaders } from '@angular/common/http';
import { Router } from '@angular/router';
import { environment } from '../../environments/environment';
import { AuthService } from './auth.service';

@Injectable({ providedIn: 'root' })
export class SessionService {
  // HttpClient без перехватчиков: сама проверка не должна запускать проверку снова
  private http = new HttpClient(inject(HttpBackend));
  private auth = inject(AuthService);
  private router = inject(Router);
  private checking = false;

  verify(): void {
    const token = this.auth.user()?.token;
    if (!token || this.checking) return;
    this.checking = true;
    const headers = new HttpHeaders({ Authorization: `Bearer ${token}` });
    this.http.get(`${environment.apiUrl}/session/`, { headers }).subscribe({
      next: () => (this.checking = false),
      error: (err) => {
        this.checking = false;
        // Выходим только если сервер точно не узнаёт токен (401), а не при обрыве сети
        if (err?.status === 401 && this.auth.user()?.token === token) {
          this.auth.logout();
          this.router.navigate(['/login'], { queryParams: { expired: 1 } });
        }
      },
    });
  }
}
