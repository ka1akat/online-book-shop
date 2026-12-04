// Новый пароль: страница открывается по ссылке из письма (/reset-password/<uid>/<token>).
// Ссылка работает один раз и недолго. После смены пароля все старые входы на сайте перестают действовать.

import { Component, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService, errorText } from '../../services/api.service';
import { PasswordEyeComponent } from '../../password-eye.component';
import { LanguageService } from '../../services/language.service';

@Component({
  selector: 'app-reset-password',
  imports: [FormsModule, PasswordEyeComponent, RouterLink],
  template: `<section class="auth-page">
    <div class="panel auth-card">
      <h1>{{ language.tr('Choose a new password') }}</h1>

      @if (done()) {
        <p class="alert alert-ok">{{ language.tr(message()) }}</p>
        <a class="btn btn-wide" routerLink="/login">{{ language.tr('Log in') }}</a>
      } @else {
        <form class="form" (ngSubmit)="submit()">
          <label>
            {{ language.tr('New password') }}
            <span class="password-field">
              <input #pass name="password" type="password" [(ngModel)]="password" autocomplete="new-password" required />
              <app-password-eye [field]="pass" />
            </span>
          </label>
          <label>
            {{ language.tr('Repeat the new password') }}
            <span class="password-field">
              <input #pass2 name="repeat" type="password" [(ngModel)]="repeat" autocomplete="new-password" required />
              <app-password-eye [field]="pass2" />
            </span>
          </label>
          @if (error()) {
            <p class="alert alert-error">{{ language.tr(error()) }}</p>
            @if (linkProblem()) {
              <a routerLink="/forgot-password">{{ language.tr('Request a new link') }}</a>
            }
          }
          <button class="btn btn-wide" type="submit" [disabled]="sending() || !password">
            {{ language.tr(sending() ? 'Changing…' : 'Change password') }}
          </button>
        </form>
      }
    </div>
  </section>`,
})
export class ResetPasswordComponent {
  private api = inject(ApiService);
  language = inject(LanguageService);

  // Значения берутся из адреса страницы (включено withComponentInputBinding в app.config.ts)
  uid = input.required<string>();
  token = input.required<string>();

  password = '';
  repeat = '';
  sending = signal(false);
  done = signal(false);
  message = signal('');
  error = signal('');
  linkProblem = signal(false);

  submit(): void {
    this.error.set('');
    this.linkProblem.set(false);
    if (this.password !== this.repeat) {
      this.error.set('Passwords do not match.');
      return;
    }
    this.sending.set(true);
    this.api.confirmPasswordReset(this.uid(), this.token(), this.password).subscribe({
      next: (r) => {
        this.message.set(r.detail);
        this.done.set(true);
        this.sending.set(false);
      },
      error: (err) => {
        this.error.set(errorText(err));
        // 400 с этим текстом значит, что ссылка недействительна: тогда предлагаем запросить новую
        this.linkProblem.set(err.status === 400 && String(err.error?.detail ?? '').includes('reset link'));
        this.sending.set(false);
      },
    });
  }
}
