import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { AuthService } from '../../../services/auth.service';
import { StoreService, Product, UserAccess } from '../../../services/store.service';

@Component({
  selector: 'app-store',
  imports: [CommonModule],
  templateUrl: './store.html',
  styleUrl: './store.css',
  standalone: true,
})
export class Store implements OnInit {
  isLoggedIn = false;
  products: Product[] = [];
  userAccess: UserAccess = { tiers: [] };
  loading = true;
  error: string | null = null;
  purchaseLoading: { [key: string]: boolean } = {};
  cancelLoading = false;

  tierInfo: { [key: string]: { chapters: number; description: string } } = {
    '5': { chapters: 5, description: 'Access to 5 additional advanced chapters' },
    '15': { chapters: 15, description: 'Access to 15 additional advanced chapters' },
    '50': { chapters: 50, description: 'Access to all 50 advanced chapters' }
  };

  constructor(
    private authService: AuthService,
    private storeService: StoreService,
    private router: Router
  ) {}

  ngOnInit(): void {
    this.authService.currentUser$.subscribe(user => {
      this.isLoggedIn = !!user;
      if (this.isLoggedIn) {
        this.loadStoreData();
      } else {
        this.loading = false;
      }
    });
  }

  loadStoreData(): void {
    this.loading = true;
    this.error = null;

    this.storeService.getProducts().subscribe({
      next: (products) => {
        this.products = Array.isArray(products) 
          ? products.sort((a, b) => parseInt(a.tier) - parseInt(b.tier))
          : [];
        this.loadUserAccess();
      },
      error: (err) => {
        console.error('Error loading products:', err);
        this.error = 'Failed to load store products.';
        this.loading = false;
      }
    });
  }

  loadUserAccess(): void {
    this.storeService.getMyAccess().subscribe({
      next: (access) => {
        this.userAccess = {
          tiers: access?.tiers || [],
          tier: access?.tier,
          tier_display: access?.tier_display,
          granted_at: access?.granted_at,
          expires_at: access?.expires_at,
          cancelled_at: access?.cancelled_at,
          is_cancelled: access?.is_cancelled
        };
        this.loading = false;
      },
      error: (err) => {
        console.error('Error loading user access:', err);
        this.userAccess = { tiers: [] };
        this.loading = false;
      }
    });
  }

  hasTier(tier: string): boolean {
    return this.userAccess.tiers.includes(tier);
  }

  hasAnyTiers(): boolean {
    return this.userAccess.tiers.length > 0;
  }

  simulatePurchase(tier: string): void {
    this.purchaseLoading[tier] = true;
    this.error = null;

    this.storeService.simulatePurchase(tier).subscribe({
      next: (response) => {
        console.log('Purchase successful:', response);
        this.loadUserAccess();
        this.purchaseLoading[tier] = false;
      },
      error: (err) => {
        console.error('Purchase error:', err);
        this.error = 'Failed to process purchase. Please try again.';
        this.purchaseLoading[tier] = false;
      }
    });
  }

  goToLogin(): void {
    this.router.navigate(['/login']);
  }

  formatPrice(cents: number): string {
    return (cents / 100).toFixed(2);
  }

  cancelSubscription(): void {
    if (!confirm('Are you sure you want to cancel your subscription? You will retain access until the end of your billing period.')) {
      return;
    }
    
    this.cancelLoading = true;
    this.error = null;

    this.storeService.cancelSubscription().subscribe({
      next: (response) => {
        console.log('Subscription cancelled:', response);
        this.loadUserAccess();
        this.cancelLoading = false;
      },
      error: (err) => {
        console.error('Cancel error:', err);
        this.error = err.error?.detail || 'Failed to cancel subscription. Please try again.';
        this.cancelLoading = false;
      }
    });
  }

  formatDate(dateStr: string | undefined): string {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { 
      year: 'numeric', 
      month: 'long', 
      day: 'numeric' 
    });
  }
}
