// Первая глава кабинета: «полки» покупателя.
// Каждая полка — раздел кабинета (избранное, купленные, лист ожидания, корзина), книги на ней стоят корешками.
// Клик по корешку открывает книгу, клик по названию полки — раздел кабинета.

import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { AccountService } from '../../services/account.service';
import { AuthService } from '../../services/auth.service';
import { CartService } from '../../services/cart.service';
import { LanguageService } from '../../services/language.service';
import { coverColor } from '../../book-cover';

// Одна книга на полке
interface Spine {
  id: string;
  title: string;
  author: string;
  faded?: boolean; // книги ещё нет (лист ожидания)
  mark?: string;   // маленькая пометка, например «×2» в корзине
}

interface Shelf {
  key: string;
  title: string;
  link: string;
  empty: string;
  books: Spine[];
}

@Component({
  selector: 'app-account-overview',
  imports: [RouterLink],
  template: `<section class="ab-overview">
    <h1 class="ab-title">{{ shelfTitle() }}</h1>
    <p class="ab-lead">{{ language.tr('Your orders, saved books and notifications in one place.') }}</p>

    @for (shelf of shelves(); track shelf.key) {
      <div class="ab-shelf">
        <a class="ab-shelf-head" [routerLink]="shelf.link">
          <span class="sp-label">[ {{ language.tr(shelf.title) }} · {{ shelf.books.length }} ]</span>
          <span class="sp-label ab-shelf-open">{{ language.tr('Open') }} →</span>
        </a>
        <div class="ab-shelf-row">
          @for (b of shelf.books; track b.id) {
            <a
              class="ab-spine"
              [class.ab-spine-faded]="b.faded"
              [routerLink]="['/books', b.id]"
              [style.--cover]="color(b.id)"
              [style.height.px]="height(b.id)"
              [style.width.px]="width(b.title)"
              [attr.title]="language.bookTitle(b.title)"
            >
              @if (b.author) { <span class="ab-spine-author">{{ language.authorName(b.author) }}</span> }
              <span class="ab-spine-title">{{ language.bookTitle(b.title) }}</span>
              @if (b.mark) { <span class="ab-spine-mark">{{ b.mark }}</span> }
            </a>
          } @empty {
            <a class="ab-shelf-empty" [routerLink]="shelf.key === 'bought' || shelf.key === 'wishlist' ? '/catalog' : shelf.link">
              {{ language.tr(shelf.empty) }}
            </a>
          }
        </div>
      </div>
    }
  </section>`,
})
export class AccountOverviewComponent implements OnInit {
  private api = inject(ApiService);
  auth = inject(AuthService);
  account = inject(AccountService);
  cart = inject(CartService);
  language = inject(LanguageService);

  private bought = signal<Spine[]>([]);

  firstName = computed(() => (this.auth.user()?.full_name || '').trim().split(/\s+/)[0] || this.language.tr('My'));

  // «Karakat's shelf» / «Полка Karakat» / «Karakat сөресі»
  shelfTitle = computed(() => {
    const name = this.firstName();
    const lang = this.language.current();
    return lang === 'ru' ? `Книжная полка: ${name}` : lang === 'kk' ? `${name}: кітап сөресі` : `${name}'s shelf`;
  });

  shelves = computed<Shelf[]>(() => [
    {
      key: 'wishlist', title: 'Wishlist', link: '/account/wishlist', empty: 'No saved books yet - find one in the catalog →',
      books: this.account.wishlist().map((p) => ({ id: p.product_id, title: p.product_name, author: p.author })),
    },
    {
      key: 'bought', title: 'Bought', link: '/account/orders', empty: 'No paid orders yet - your books will stand here →',
      books: this.bought(),
    },
    {
      key: 'waiting', title: 'Waiting list', link: '/account/notifications', empty: 'Not waiting for any book →',
      books: this.account.notifications().map((n) => ({
        id: n.product_id, title: n.product_name, author: n.author,
        faded: !n.notified, mark: n.notified ? '✓' : undefined,
      })),
    },
    {
      key: 'cart', title: 'In cart', link: '/account/cart', empty: 'The cart is empty →',
      books: this.cart.lines().map((l) => ({
        id: l.product.product_id, title: l.product.product_name, author: l.product.author,
        mark: l.quantity > 1 ? '×' + l.quantity : undefined,
      })),
    },
  ]);

  ngOnInit(): void {
    this.account.refresh();
    const token = this.auth.user()?.token;
    if (!token) return;
    // «Купленные» — книги из оплаченных заказов, каждая один раз
    this.api.getMyOrders(token).subscribe({
      next: (orders) => {
        const seen = new Map<string, Spine>();
        for (const order of orders.filter((o) => o.status === 'paid')) {
          for (const item of order.items) {
            if (!seen.has(item.product_id)) seen.set(item.product_id, { id: item.product_id, title: item.product_name, author: '' });
          }
        }
        this.bought.set([...seen.values()]);
      },
      error: () => {},
    });
  }

  color(id: string): string {
    return coverColor(id);
  }

  // Разная высота корешков, чтобы полка выглядела живой (зависит только от книги)
  height(id: string): number {
    const n = [...id].reduce((s, ch) => (s * 31 + ch.charCodeAt(0)) | 0, 7);
    return 170 + (Math.abs(n) % 5) * 12;
  }

  width(title: string): number {
    return Math.min(58, 38 + Math.floor(title.length / 4) * 2);
  }
}
