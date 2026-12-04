// Обложка книги: картинка, если она есть. Если картинки нет или она не загрузилась,
// показываем название и автора на цветном фоне.

import { Component, inject, input, signal } from '@angular/core';
import { Product } from './models';
import { LanguageService } from './services/language.service';

@Component({
  selector: 'app-book-cover',
  host: { style: 'display: contents' },
  template: `@let b = book();
    @if (b.cover_url && b.cover_url !== failedUrl()) {
      <img class="book-cover-img" [src]="b.cover_url" [alt]="language.bookTitle(b.product_name)"
           loading="lazy" (error)="failedUrl.set(b.cover_url)" />
    } @else {
      <span class="book-cover-title">{{ language.bookTitle(b.product_name) }}</span>
      <span class="book-cover-author">{{ language.authorName(b.author) }}</span>
    }`,
})
export class BookCoverComponent {
  book = input.required<Product>();
  failedUrl = signal('');
  language = inject(LanguageService);
}
