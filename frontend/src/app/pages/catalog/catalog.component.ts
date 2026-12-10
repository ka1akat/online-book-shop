import { coverColor } from '../../book-cover';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { DecimalPipe, NgTemplateOutlet } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth.service';
import { ApiService, errorText } from '../../services/api.service';
import { CartService } from '../../services/cart.service';
import { Category, Product, ProductFilters } from '../../models';
import { BookCoverComponent } from '../../book-cover.component';
import { StarsComponent } from '../../stars.component';
import { LanguageService } from '../../services/language.service';

// Текст -> слова для поиска: нижний регистр, ё = е, всё кроме букв и цифр — разделитель
function words(text: string): string[] {
  return text.toLocaleLowerCase().replace(/ё/g, 'е').split(/[^\p{L}\p{N}]+/u).filter(Boolean);
}

// Каждое слово запроса должно быть началом какого-то слова в тексте:
// «дост» находит «Достоевский», но «кинг» не находит «Хокинг»
function matches(text: string, query: string[]): boolean {
  const textWords = words(text);
  return query.every((q) => textWords.some((w) => w.startsWith(q)));
}

@Component({
  selector: 'app-catalog',
  imports: [BookCoverComponent, DecimalPipe, FormsModule, NgTemplateOutlet, RouterLink, StarsComponent],
  templateUrl: './catalog.component.html',
  host: {
    '(document:click)': 'closeSuggestionsOnOutsideClick($event)',
    '(document:keydown.escape)': 'filtersOpen.set(false)',
    '(document:keydown)': 'shelfKeys($event)',
  },
})
export class CatalogComponent implements OnInit {
  private api = inject(ApiService);
  cart = inject(CartService);
  auth = inject(AuthService);
  language = inject(LanguageService);

  products = signal<Product[]>([]);
  searchQuery = signal('');
  searchOpen = signal(false);
  selectedAuthor = signal('');
  selectedProductId = signal('');
  // Слова запроса: «Гарри поттер» -> ['гарри', 'поттер'] (без регистра, ё = е, без знаков препинания)
  private queryWords = computed(() => words(this.searchQuery()));

  authorSuggestions = computed(() => {
    const query = this.queryWords();
    if (!query.length) return [];
    const uniqueAuthors = new Map<string, string>();
    for (const product of this.products()) {
      const label = this.language.authorName(product.author);
      if (matches(`${label} ${product.author}`, query)) uniqueAuthors.set(product.author, label);
    }
    return [...uniqueAuthors].map(([value, label]) => ({ value, label }));
  });
  // Третий тип данных в поиске — категории (отдельная таблица categories в базе).
  // Ищем и по английскому названию, и по переводу: «фэнт» находит Fantasy
  categorySuggestions = computed(() => {
    const query = this.queryWords();
    if (!query.length) return [];
    return this.categories().filter((category) =>
      matches(`${this.language.category(category.category_name)} ${category.category_name}`, query));
  });
  bookSuggestions = computed(() => {
    const query = this.queryWords();
    if (!query.length) return [];
    return this.products()
      .filter((product) => matches(`${this.language.bookTitle(product.product_name)} ${product.product_name}`, query))
      .slice(0, 6);
  });
  visibleProducts = computed(() => {
    const query = this.queryWords();
    const productId = this.selectedProductId();
    const author = this.selectedAuthor();
    if (productId) return this.products().filter((product) => product.product_id === productId);
    if (author) return this.products().filter((product) => product.author === author);
    if (!query.length) return this.products();
    return this.products().filter((product) => matches([
      product.product_name,
      product.author,
      this.language.bookTitle(product.product_name),
      this.language.authorName(product.author),
      // категория книги: «fantasy» или «фэнтези» сразу показывает книги этой категории
      product.category_name ?? '',
      this.language.category(product.category_name),
    ].join(' '), query));
  });
  loading = signal(true);
  error = signal('');

  categories = signal<Category[]>([]);

  // Панель фильтров (кнопка [ FILTERS ]): категории, цена, рейтинг и сортировка в одном месте
  filtersOpen = signal(false);
  ratingOptions: (number | null)[] = [null, 4, 3, 2];
  orderingOptions: { value: ProductFilters['ordering']; key: string }[] = [
    { value: '', key: 'catalog.default' },
    { value: 'price', key: 'catalog.lowHigh' },
    { value: '-price', key: 'catalog.highLow' },
    { value: '-rating', key: 'catalog.topRated' },
  ];

  // ---------- Книжная полка ----------
  // Каталог всегда открывается полкой: покупатель сначала видит книги «на полке»
  view = signal<'shelf' | 'grid'>('shelf');
  private shelfId = signal('');
  // Выбранная книга на полке; если её нет среди найденных — первая книга
  shelfBook = computed<Product | null>(() => {
    const list = this.visibleProducts();
    return list.find((p) => p.product_id === this.shelfId()) ?? list[0] ?? null;
  });
  // Бегущая строка над полкой: ряд названий повторяется дважды, чтобы прокрутка была бесконечной
  shelfMarquee = computed(() => {
    const row = this.visibleProducts();
    return [...row, ...row].map((book, i) => ({ book, italic: i % 2 === 1, key: i }));
  });

  // Все фильтры в одном объекте. Каждый раз, когда что-то меняется,
  // отправляем их в Django, и база возвращает уже отфильтрованный список.
  filters: ProductFilters = {
    category_id: null,
    min_price: null,
    max_price: null,
    min_rating: null,
    ordering: '',
  };

  // Цвет «обложки» зависит от жанра — просто для красоты

  ngOnInit(): void {
    this.api.getCategories().subscribe({ next: (items) => this.categories.set(items) });
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getProducts(this.filters).subscribe({
      next: (list) => { this.products.set(list); this.loading.set(false); },
      error: (err) => { this.error.set(this.language.tr(errorText(err))); this.loading.set(false); },
    });
  }

  selectCategory(categoryId: number | null): void {
    // Новая категория — новый просмотр: старый поиск и выбранная книга/автор сбрасываются,
    // иначе можно получить пустой список (книга из подсказок не входит в эту категорию)
    this.clearSearch();
    this.setCategory(categoryId);
  }

  private setCategory(categoryId: number | null): void {
    if (this.filters.category_id === categoryId) return;
    this.filters.category_id = categoryId;
    this.load();
  }

  updateSearch(value: string): void {
    this.searchQuery.set(value);
    this.selectedAuthor.set('');
    this.selectedProductId.set('');
    this.searchOpen.set(true);
    // Поиск идёт по всему каталогу, а не только по выбранной категории
    if (value.trim()) this.setCategory(null);
  }

  private clearSearch(): void {
    this.searchQuery.set('');
    this.selectedAuthor.set('');
    this.selectedProductId.set('');
    this.searchOpen.set(false);
  }

  closeSuggestions(): void {
    this.searchOpen.set(false);
  }

  // Клик мимо поля поиска и списка подсказок закрывает список
  closeSuggestionsOnOutsideClick(event: MouseEvent): void {
    const target = event.target as HTMLElement | null;
    if (!target?.closest('.catalog-search-wrap')) this.searchOpen.set(false);
  }

  chooseAuthor(author: string): void {
    this.selectedAuthor.set(author);
    this.selectedProductId.set('');
    this.searchQuery.set(this.language.authorName(author));
    this.searchOpen.set(false);
    this.setCategory(null);
  }

  // Клик по категории в подсказках: поиск очищается, каталог показывает книги этой категории
  chooseCategory(category: Category): void {
    this.selectCategory(category.category_id);
  }

  chooseBook(product: Product): void {
    this.selectedProductId.set(product.product_id);
    this.selectedAuthor.set('');
    this.searchQuery.set(this.language.bookTitle(product.product_name));
    this.searchOpen.set(false);
  }

  resetFilters(): void {
    this.filters = { ...this.filters, min_price: null, max_price: null, min_rating: null, ordering: '' };
    this.load();
  }

  // Сколько фильтров включено — это число видно на кнопке [ FILTERS · 2 ]
  activeCount(): number {
    const f = this.filters;
    return [f.category_id !== null, f.min_price !== null || f.max_price !== null, f.min_rating !== null, f.ordering !== '']
      .filter(Boolean).length;
  }

  setRating(value: number | null): void {
    this.filters.min_rating = value;
    this.load();
  }

  setOrdering(value: ProductFilters['ordering']): void {
    this.filters.ordering = value;
    this.load();
  }

  clearPrice(): void {
    this.filters.min_price = null;
    this.filters.max_price = null;
    this.load();
  }

  resetAll(): void {
    this.clearSearch();
    this.filters = { category_id: null, min_price: null, max_price: null, min_rating: null, ordering: '' };
    this.load();
  }

  categoryLabel(): string {
    const category = this.categories().find((c) => c.category_id === this.filters.category_id);
    return category ? this.language.category(category.category_name) : '';
  }

  orderingLabel(): string {
    const option = this.orderingOptions.find((o) => o.value === this.filters.ordering);
    return option ? this.language.text(option.key) : '';
  }

  hasExtraFilters(): boolean {
    const f = this.filters;
    return f.min_price !== null || f.max_price !== null || f.min_rating !== null || f.ordering !== '';
  }

  coverColor(p: Product): string {
    return coverColor(p.product_id);
  }

  setView(view: 'shelf' | 'grid'): void {
    this.view.set(view);
  }

  // Убрать один экземпляр из корзины (при нуле книга уходит из корзины)
  removeOne(p: Product): void {
    this.cart.setQuantity(p, this.cart.quantityOf(p.product_id) - 1);
  }

  selectShelf(book: Product): void {
    this.shelfId.set(book.product_id);
    // Ждём, пока Angular нарисует обложку, и прокручиваем полку к ней
    setTimeout(() => document.getElementById('shelf-' + book.product_id)
      ?.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' }), 30);
  }

  moveShelf(step: number): void {
    const list = this.visibleProducts();
    const current = this.shelfBook();
    if (!list.length || !current) return;
    const i = list.findIndex((p) => p.product_id === current.product_id);
    this.selectShelf(list[(i + step + list.length) % list.length]);
  }

  // Стрелки ← → листают полку (но не когда человек печатает в поле поиска или цены)
  shelfKeys(event: KeyboardEvent): void {
    if (this.view() !== 'shelf' || this.filtersOpen()) return;
    const tag = (event.target as HTMLElement | null)?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
    if (event.key === 'ArrowLeft') { event.preventDefault(); this.moveShelf(-1); }
    if (event.key === 'ArrowRight') { event.preventDefault(); this.moveShelf(1); }
  }

  // У каждой книги свои толщина, высота и узор — но всегда одинаковые (считаются из её номера)
  private hash(p: Product): number {
    return [...p.product_id].reduce((s, ch) => (s * 31 + ch.charCodeAt(0)) % 100003, 11);
  }
  spineWidth(p: Product): number { return 46 + (this.hash(p) % 5) * 7; }
  spineHeight(p: Product): number { return 290 + (this.hash(p) % 7) * 12; }
  pattern(p: Product): number { return this.hash(p) % 4; }

  canAdd(p: Product): boolean {
    return this.cart.quantityOf(p.product_id) < p.available;
  }
}
