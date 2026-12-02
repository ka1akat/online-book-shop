// Переписка по одному обращению: сообщения покупателя и поддержки по порядку и поле «Написать ещё».
// Используется на странице заказа и в «Моих обращениях».

import { Component, inject, input, output, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService, errorText } from './services/api.service';
import { LanguageService } from './services/language.service';
import { CustomerTicket } from './models';

@Component({
  selector: 'app-ticket-thread',
  imports: [DatePipe, FormsModule],
  template: `
    <div class="thread">
      @for (m of ticket().messages; track m.message_id) {
        <div class="msg" [class.msg-support]="m.author === 'support'">
          <div class="line small">
            <strong>{{ language.tr(m.author === 'support' ? 'Support' : 'You') }}</strong>
            <span class="muted">{{ m.created_at | date: 'dd.MM.yyyy HH:mm':undefined:language.dateLocale() }}</span>
          </div>
          <p>{{ m.text }}</p>
        </div>
      } @empty {
        <div class="msg"><p>{{ ticket().message }}</p></div>
      }

      @if (!writing()) {
        <button class="btn btn-secondary btn-small" type="button" (click)="writing.set(true)">
          {{ language.tr('Write a message') }}
        </button>
      } @else {
        <form class="form" (ngSubmit)="send()">
          @if (ticket().status === 'closed') {
            <p class="muted small">{{ language.tr('This request is closed. If you write again, it will be reopened.') }}</p>
          }
          <textarea
            name="message"
            rows="3"
            maxlength="1000"
            [placeholder]="language.tr('Your message (at least 10 characters, no links or rude words)')"
            [(ngModel)]="text"
          ></textarea>
          @if (error()) {
            <p class="alert alert-error">{{ language.tr(error()) }}</p>
          }
          <div class="line">
            <button class="btn btn-small" type="submit" [disabled]="text.trim().length < 10 || sending()">
              {{ language.tr(sending() ? 'Sending…' : 'Send message') }}
            </button>
            <button class="btn btn-secondary btn-small" type="button" (click)="cancel()">
              {{ language.tr('Cancel') }}
            </button>
          </div>
        </form>
      }
    </div>
  `,
})
export class TicketThreadComponent {
  private api = inject(ApiService);
  language = inject(LanguageService);

  ticket = input.required<CustomerTicket>();
  updated = output<CustomerTicket>(); // обращение с новой перепиской после отправки

  writing = signal(false);
  sending = signal(false);
  error = signal('');
  text = '';

  send(): void {
    if (this.text.trim().length < 10 || this.sending()) return;
    this.sending.set(true);
    this.error.set('');
    const t = this.ticket();
    this.api.addTicketMessage(t.order_code, t.ticket_id, this.text.trim()).subscribe({
      next: (fresh) => {
        this.updated.emit(fresh);
        this.text = '';
        this.writing.set(false);
        this.sending.set(false);
      },
      // Если текст не прошёл проверку, он остаётся в поле, чтобы его можно было исправить
      error: (err) => {
        this.error.set(errorText(err));
        this.sending.set(false);
      },
    });
  }

  cancel(): void {
    this.writing.set(false);
    this.error.set('');
    this.text = '';
  }
}
