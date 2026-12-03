// Корневой компонент: шапка сайта + место, куда роутер вставляет текущую страницу.

import { Component, inject, signal } from '@angular/core';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';
import { AccountService } from './services/account.service';
import { AuthService } from './services/auth.service';
import { CartService } from './services/cart.service';
import { LanguageService } from './services/language.service';
import { ThemeService } from './services/theme.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app.component.html',
})
export class AppComponent {
  language = inject(LanguageService);
  cart = inject(CartService);
  auth = inject(AuthService);
  account = inject(AccountService); // счётчики уведомлений и избранного в меню
  theme = inject(ThemeService);

  // Мобильное меню (кнопка ☰ видна только на узком экране)
  menuOpen = signal(false);

  constructor() {
    // Перешли на другую страницу — закрываем меню
    inject(Router)
      .events.pipe(filter((event) => event instanceof NavigationEnd))
      .subscribe((event) => {
        this.menuOpen.set(false);
        // Класс is-account на <html>: в личном кабинете свой дизайн, на остальных страницах - пастельный фон.
        // Раньше это проверялось через CSS :has(.account), но Safari не всегда пересчитывает :has
        // после ухода из кабинета, и фон оставался бежевым.
        const url = (event as NavigationEnd).urlAfterRedirects;
        document.documentElement.classList.toggle('is-account', url.startsWith('/account'));
      });
  }

  toggleMenu(): void {
    this.menuOpen.update((open) => !open);
  }
}
