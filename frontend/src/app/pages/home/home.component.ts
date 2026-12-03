// Главная в стиле «витрины» (по мотивам Stripe Press):
// бегущая строка с названиями книг, большая 3D-книга на пастельном фоне, справа описание и «в корзину»,
// ниже блок [ PRAISE ] с отзывами покупателей именно о той книге, что сейчас показана.
// Книги — три лучшие по оценкам покупателей (GET /api/products/top-rated/?limit=3).

import { Component, OnInit, computed, effect, inject, signal } from '@angular/core';
import { DatePipe, DecimalPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { AuthService } from '../../services/auth.service';
import { CartService } from '../../services/cart.service';
import { LanguageService } from '../../services/language.service';
import { Product, Review } from '../../models';
import { StarsComponent } from '../../stars.component';

// Те же цвета «обложек», что и в каталоге, чтобы книга выглядела одинаково везде
const PALETTE = ['#2f5d50', '#8a3b2e', '#3b4a7a', '#6b4f2a', '#5a3d6e', '#2d6170'];

@Component({
  selector: 'app-home',
  imports: [DatePipe, DecimalPipe, RouterLink, StarsComponent],
  templateUrl: './home.component.html',
  host: {
    '(document:keydown.arrowleft)': 'prev()',
    '(document:keydown.arrowright)': 'next()',
  },
})
export class HomeComponent implements OnInit {
  private api = inject(ApiService);
  auth = inject(AuthService);
  cart = inject(CartService);
  language = inject(LanguageService);

  books = signal<Product[]>([]);
  index = signal(0);
  current = computed<Product | null>(() => this.books()[this.index()] ?? null);
  // Отзывы покупателей о книгах: product_id -> список. Грузим один раз на книгу и запоминаем
  private reviewsByBook = signal<Record<string, Review[] | undefined>>({});
  reviews = computed<Review[]>(() => {
    const book = this.current();
    return book ? (this.reviewsByBook()[book.product_id] ?? []).slice(0, 4) : [];
  });
  reviewsLoaded = computed(() => {
    const book = this.current();
    return !!book && this.reviewsByBook()[book.product_id] !== undefined;
  });

  constructor() {
    // Когда листаем книги, подгружаем отзывы для новой книги
    effect(() => {
      const book = this.current();
      if (book && this.reviewsByBook()[book.product_id] === undefined) this.loadReviews(book.product_id);
    });
  }

  // Наклон 3D-книги за мышкой (в градусах)
  tiltX = signal(0);
  tiltY = signal(0);

  // Бегущая строка: названия повторяются, а весь ряд дублируется — так прокрутка бесконечная без «скачка»
  marquee = computed(() => {
    const books = this.books();
    if (!books.length) return [];
    const row = Array.from({ length: Math.max(2, Math.ceil(6 / books.length)) }, () => books).flat();
    return [...row, ...row].map((book, i) => ({ book, rank: books.indexOf(book) + 1, italic: i % 2 === 1, key: i }));
  });

  ngOnInit(): void {
    this.api.getTopRated(3).subscribe({
      next: (top) => {
        this.books.set(top);
        // На новом сайте отзывов может быть мало: добираем до трёх книг из каталога
        if (top.length < 3) this.fillFromCatalog(top);
      },
      error: () => this.fillFromCatalog([]),
    });
  }

  private loadReviews(productId: string): void {
    this.api.getReviews(productId).subscribe({
      next: (list) => this.reviewsByBook.update((m) => ({ ...m, [productId]: list })),
      error: () => this.reviewsByBook.update((m) => ({ ...m, [productId]: [] })),
    });
  }

  private fillFromCatalog(top: Product[]): void {
    const filters = { category_id: null, min_price: null, max_price: null, min_rating: null, ordering: '-rating' as const };
    this.api.getProducts(filters).subscribe({
      next: (all) => {
        const taken = new Set(top.map((b) => b.product_id));
        this.books.set([...top, ...all.filter((b) => !taken.has(b.product_id))].slice(0, 3));
      },
    });
  }

  select(i: number): void {
    const count = this.books().length;
    if (count) this.index.set(((i % count) + count) % count);
  }
  prev(): void { this.select(this.index() - 1); }
  next(): void { this.select(this.index() + 1); }

  tilt(event: MouseEvent): void {
    const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
    const x = (event.clientX - box.left) / box.width - 0.5;
    const y = (event.clientY - box.top) / box.height - 0.5;
    this.tiltY.set(Math.round(x * 30));
    this.tiltX.set(Math.round(-y * 16));
  }
  resetTilt(): void { this.tiltX.set(0); this.tiltY.set(0); }

  coverColor(book: Product): string {
    const n = [...book.product_id].reduce((s, ch) => s * 31 + ch.charCodeAt(0), 7);
    return PALETTE[n % PALETTE.length];
  }

  // Аватар отзыва: первые буквы имени и цвет, который всегда одинаковый для одного имени
  initials(name: string): string {
    return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join('') || '?';
  }
  avatarColor(name: string): string {
    const n = [...name].reduce((s, ch) => (s * 31 + ch.charCodeAt(0)) | 0, 7);
    return PALETTE[Math.abs(n) % PALETTE.length];
  }

  // Кнопка «−»: убираем один экземпляр, при нуле книга уходит из корзины
  removeOne(book: Product): void {
    this.cart.setQuantity(book, this.cart.quantityOf(book.product_id) - 1);
  }

  canAdd(book: Product): boolean {
    return this.cart.quantityOf(book.product_id) < book.available;
  }
}
