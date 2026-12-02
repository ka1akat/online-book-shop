// Забыли пароль: покупатель вводит email, и ему приходит письмо со ссылкой для выбора нового пароля.
// Ответ сайта всегда одинаковый (есть такой email или нет), чтобы нельзя было узнавать чужие адреса.

import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService, errorText } from '../../services/api.service';
import { LanguageService } from '../../services/language.service';

@Component({
  selector: 'app-forgot-password',
  imports: [FormsModule, RouterLink],
  template: `<section class="auth-page">
    <div class="panel auth-card">
      <h1>{{ language.tr('Reset your password') }}</h1>

      @if (done()) {
        <h2>{{ language.tr('Check your e-mail') }}</h2>
        <p class="alert alert-ok">{{ language.tr(message()) }}</p>
      } @else {
        <p class="muted">{{ language.tr('Enter the e-mail of your account and we will send you a link to choose a new password.') }}</p>
        <form class="form" (ngSubmit)="submit()">
          <label>
            {{ language.tr('Email') }}
            <input name="email" type="email" [(ngModel)]="email" autocomplete="email" required />
          </label>
          @if (error()) {
            <p class="alert alert-error">{{ language.tr(error()) }}</p>
          }
          <button class="btn btn-wide" type="submit" [disabled]="sending() || !email.includes('@')">
            {{ language.tr(sending() ? 'Sending…' : 'Send reset link') }}
          </button>
        </form>
      }

      <p class="muted small auth-switch"><a routerLink="/login">{{ language.tr('Back to log in') }}</a></p>
    </div>
  </section>`,
})
export class ForgotPasswordComponent {
  private api = inject(ApiService);
  language = inject(LanguageService);

  email = '';
  sending = signal(false);
  done = signal(false);
  message = signal('');
  error = signal('');

  submit(): void {
    this.sending.set(true);
    this.error.set('');
    this.api.requestPasswordReset(this.email.trim()).subscribe({
      next: (r) => {
        this.message.set(r.detail);
        this.done.set(true);
        this.sending.set(false);
      },
      error: (err) => {
        this.error.set(errorText(err));
        this.sending.set(false);
      },
    });
  }
}
