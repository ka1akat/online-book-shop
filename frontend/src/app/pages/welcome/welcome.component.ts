// Первая страница для гостя (по мотивам Superrbook): слева приветствие с «рукописными» словами,
// справа закрытая наклонённая книга. По кнопке «Open the book» (или клику по книге) текст плавно уходит,
// книга выезжает в центр и медленно открывается — внутри приглашение войти или зарегистрироваться.
// «Continue as guest» пускает на сайт без аккаунта.
// Гость видит её один раз за визит (sessionStorage), вошедший пользователь — никогда.

import { Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { LanguageService } from '../../services/language.service';
import { markWelcomeSeen } from '../../auth.guard';

@Component({
  selector: 'app-welcome',
  templateUrl: './welcome.component.html',
})
export class WelcomeComponent {
  language = inject(LanguageService);
  private router = inject(Router);

  open = signal(false);
  // Книга открывается только по действию гостя — чтобы он успел прочитать приветствие
  openBook(): void {
    this.open.set(true);
  }

  // Log in / Sign up / гость — больше не показываем приглашение в этот визит
  go(path: string): void {
    markWelcomeSeen();
    this.router.navigateByUrl(path);
  }
}
