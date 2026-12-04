// Кнопка-глазик рядом с полем пароля: показывает или скрывает введённый пароль.

import { Component, inject, input, signal } from '@angular/core';
import { LanguageService } from './services/language.service';

@Component({
  selector: 'app-password-eye',
  template: `<button type="button" class="password-eye" (click)="toggle()" [attr.aria-pressed]="shown()"
            [attr.aria-label]="language.tr('Show password')" [title]="language.tr(shown() ? 'Hide password' : 'Show password')">
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.4"
         stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z" />
      <circle cx="12" cy="12" r="2.8" />
      @if (!shown()) { <path d="M4 20 20 4" /> }
    </svg>
  </button>`,
})
export class PasswordEyeComponent {
  language = inject(LanguageService);
  field = input.required<HTMLInputElement>();
  shown = signal(false);

  toggle(): void {
    this.shown.update((v) => !v);
    this.field().type = this.shown() ? 'text' : 'password';
  }
}
