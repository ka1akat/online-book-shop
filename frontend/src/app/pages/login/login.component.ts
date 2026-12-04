import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ApiService, errorText } from '../../services/api.service';
import { AuthService } from '../../services/auth.service';
import { PasswordEyeComponent } from '../../password-eye.component';
import { LanguageService } from '../../services/language.service';

@Component({
  selector: 'app-login',
  imports: [FormsModule, PasswordEyeComponent, RouterLink],
  templateUrl: './login.component.html',
})
export class LoginComponent {
  private api = inject(ApiService);
  private auth = inject(AuthService);
  private router = inject(Router);
  language = inject(LanguageService);

  email = '';
  password = '';
  sending = signal(false);
  error = signal('');
  // ?expired=1 — сайт сам вышел из аккаунта, потому что вход на сервере истёк
  expired = inject(ActivatedRoute).snapshot.queryParamMap.has('expired');

  submit(): void {
    this.sending.set(true);
    this.error.set('');
    this.api.login(this.email, this.password).subscribe({
      next: (user) => {
        this.auth.setUser(user);
        this.router.navigate([user.role ? '/account/staff' : '/account']); // сотрудник — в свою панель, покупатель — в кабинет
      },
      error: (err) => {
        this.error.set(this.language.tr(errorText(err)));
        this.sending.set(false);
      },
    });
  }
}
