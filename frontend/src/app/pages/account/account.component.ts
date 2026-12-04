// Личный кабинет в виде открытой книги.
// Левая страница всегда одна: «Ex libris» (книжный знак с именем) и «Оглавление» — разделы кабинета как главы.
// Правая страница — выбранная глава: дочерние маршруты /account/... (см. app.routes.ts) показываются в <router-outlet>.

import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';
import { ApiService } from '../../services/api.service';
import { AccountService } from '../../services/account.service';
import { AuthService } from '../../services/auth.service';
import { CartService } from '../../services/cart.service';
import { LanguageService } from '../../services/language.service';

// Главы оглавления: адрес, название и римская цифра
const CHAPTERS = [
  { path: '/account', title: 'Profile', roman: 'I' },
  { path: '/account/for-you', title: 'For you', roman: 'II' },
  { path: '/account/cart', title: 'Cart', roman: 'III' },
  { path: '/account/orders', title: 'My orders', roman: 'IV' },
  { path: '/account/tickets', title: 'My requests', roman: 'V' },
  { path: '/account/wishlist', title: 'Wishlist', roman: 'VI' },
  { path: '/account/notifications', title: 'Notifications', roman: 'VII' },
  { path: '/account/staff', title: 'Staff', roman: 'VIII' }, // только для сотрудников
] as const;

@Component({
  selector: 'app-account',
  imports: [DatePipe, RouterLink, RouterLinkActive, RouterOutlet],
  template: `@if (auth.user(); as user) {
    <div class="account ab-book">
      <!-- Левая страница: книжный знак и оглавление -->
      <aside class="ab-page ab-page-left">
        <div class="ab-exlibris">
          <span class="sp-label">[ Ex libris ]</span>
          <!-- Фото покупателя: клик по кругу — выбрать новое фото -->
          <button type="button" class="ab-seal" (click)="photoInput.click()" [disabled]="photoBusy()"
                  [attr.aria-label]="language.tr('Change photo')" [attr.title]="language.tr('Change photo')">
            @if (account.avatar()) {
              <img [src]="account.avatar()" alt="" />
            } @else {
              {{ initial(user.full_name || user.email) }}
            }
            <span class="ab-seal-edit" aria-hidden="true">{{ photoBusy() ? '…' : '✎' }}</span>
          </button>
          <input #photoInput type="file" accept="image/jpeg,image/png,image/webp" hidden (change)="onPhoto($event)" />
          <strong class="ab-name">{{ user.full_name }}</strong>
          <span class="ab-email">{{ user.email }}</span>
          <span class="ab-photo-actions">
            <button type="button" (click)="photoInput.click()" [disabled]="photoBusy()">[ {{ language.tr(account.avatar() ? 'Change photo' : 'Add photo') }} ]</button>
            @if (account.avatar()) {
              <button type="button" (click)="account.removeAvatar()" [disabled]="photoBusy()">[ {{ language.tr('Remove') }} ]</button>
            }
          </span>
          @if (photoError()) { <span class="ab-photo-error">{{ language.tr(photoError()) }}</span> }
        </div>

        <nav class="ab-contents" [attr.aria-label]="language.tr('My account')">
          <span class="sp-label">[ {{ language.tr('Contents') }} ]</span>
          @for (c of chapters(); track c.path) {
            <a
              class="ab-chapter"
              [routerLink]="c.path"
              routerLinkActive="active"
              [routerLinkActiveOptions]="{ exact: c.path === '/account' }"
            >
              <span class="ab-roman">{{ c.roman }}.</span>
              <span class="ab-chapter-title">{{ language.tr(c.title) }}</span>
              <span class="ab-dots" aria-hidden="true"></span>
              <span class="ab-count">{{ count(c.path) }}</span>
            </a>
          }
        </nav>

        <button class="ab-logout" type="button" (click)="logout()">[ {{ language.tr('Log out') }} ]</button>
      </aside>

      <!-- Правая страница: выбранная глава -->
      <div class="ab-page ab-page-right account-main">
        <div class="ab-running-head">
          <span class="sp-label">[ {{ language.tr('Chapter') }} {{ current().roman }} · {{ language.tr(current().title) }} ]</span>
          <span class="sp-label">{{ today | date: 'd MMM y' : undefined : language.dateLocale() }}</span>
        </div>
        <router-outlet />
      </div>
    </div>
  }`,
})
export class AccountComponent implements OnInit {
  private api = inject(ApiService);
  auth = inject(AuthService);
  account = inject(AccountService);
  cart = inject(CartService);
  language = inject(LanguageService);
  private router = inject(Router);

  chapters = computed(() => CHAPTERS.filter((c) => c.path !== '/account/staff' || this.auth.user()?.role));
  today = new Date();
  photoBusy = signal(false);
  photoError = signal('');
  ordersCount = signal<number | null>(null);
  ticketsCount = signal<number | null>(null);

  // Какая глава открыта сейчас (по адресу страницы)
  private url = signal(this.router.url);
  current = computed(() => {
    const path = this.url().split('?')[0];
    return [...CHAPTERS].reverse().find((c) => path.startsWith(c.path)) ?? CHAPTERS[0];
  });

  constructor() {
    this.router.events
      .pipe(filter((e) => e instanceof NavigationEnd))
      .subscribe((e) => this.url.set((e as NavigationEnd).urlAfterRedirects));
  }

  ngOnInit(): void {
    const token = this.auth.user()?.token;
    if (!token) return;
    this.api.getMyOrders(token).subscribe({ next: (list) => this.ordersCount.set(list.length), error: () => {} });
    this.api.getMyTickets(token).subscribe({ next: (list) => this.ticketsCount.set(list.length), error: () => {} });
  }

  // Число справа в оглавлении — как номер страницы, только это количество
  count(path: string): string {
    switch (path) {
      case '/account/cart': return String(this.cart.count());
      case '/account/orders': return this.ordersCount() === null ? '…' : String(this.ordersCount());
      case '/account/tickets': return this.ticketsCount() === null ? '…' : String(this.ticketsCount());
      case '/account/wishlist': return String(this.account.wishlist().length);
      case '/account/notifications': return String(this.account.notifications().length);
      default: return '·';
    }
  }

  // Выбрали файл — уменьшаем и сохраняем
  async onPhoto(event: Event): Promise<void> {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = ''; // чтобы можно было снова выбрать тот же файл
    if (!file) return;
    this.photoError.set('');
    this.photoBusy.set(true);
    try {
      await this.account.setAvatarFromFile(file);
    } catch (e) {
      this.photoError.set(e instanceof Error ? e.message : 'Could not save the photo. Try again.');
    } finally {
      this.photoBusy.set(false);
    }
  }

  initial(name: string): string {
    return name.trim().charAt(0).toUpperCase();
  }

  logout(): void {
    this.auth.logout();
    this.router.navigate(['/']);
  }
}
