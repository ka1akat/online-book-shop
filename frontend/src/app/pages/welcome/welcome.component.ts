// Первая страница для гостя: закрытая книга на столе. Через секунду (или по клику) обложка открывается,
// а внутри — приглашение войти или зарегистрироваться. «Continue as guest» пускает на сайт без аккаунта.
// Гость видит её один раз за визит (sessionStorage), вошедший пользователь — никогда.

import { Component, OnDestroy, OnInit, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { LanguageService } from '../../services/language.service';
import { markWelcomeSeen } from '../../auth.guard';

@Component({
  selector: 'app-welcome',
  templateUrl: './welcome.component.html',
})
export class WelcomeComponent implements OnInit, OnDestroy {
  language = inject(LanguageService);
  private router = inject(Router);

  open = signal(false);
  private timer?: ReturnType<typeof setTimeout>;

  ngOnInit(): void {
    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    this.timer = setTimeout(() => this.open.set(true), reduced ? 0 : 1100);
  }

  ngOnDestroy(): void {
    clearTimeout(this.timer);
  }

  toggle(): void {
    clearTimeout(this.timer);
    this.open.update((v) => !v);
  }

  // Log in / Sign up / гость — больше не показываем приглашение в этот визит
  go(path: string): void {
    markWelcomeSeen();
    this.router.navigateByUrl(path);
  }
}
