import { Component, OnInit, AfterViewInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import { AuthService } from '../../../services/auth.service';
import { StoreService, Product } from '../../../services/store.service';
import { environment } from '../../../../environments/environment';

@Component({
  selector: 'app-paypal-checkout',
  imports: [CommonModule],
  templateUrl: './paypal-checkout.html',
  styleUrl: './paypal-checkout.css',
  standalone: true,
})
export class PayPalCheckout implements OnInit, AfterViewInit {
  product: Product | null = null;
  loading = true;
  error: string | null = null;
  paypalLoaded = false;
  productId: number | null = null;

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private authService: AuthService,
    private storeService: StoreService
  ) {}

  ngOnInit(): void {
    // Get product ID from route
    this.route.params.subscribe(params => {
      this.productId = +params['id'];
      this.loadProduct();
    });
  }

  ngAfterViewInit(): void {
    // PayPal buttons will be rendered after product loads
  }

  loadProduct(): void {
    if (!this.productId) {
      this.error = 'Invalid product ID';
      this.loading = false;
      return;
    }

    this.storeService.getProducts().subscribe({
      next: (products) => {
        this.product = products.find(p => p.id === this.productId) || null;
        
        if (!this.product) {
          this.error = 'Product not found';
          this.loading = false;
          return;
        }

        if (!this.product.paypal_plan_id) {
          this.error = 'This product does not have PayPal configured';
          this.loading = false;
          return;
        }

        this.loading = false;
        
        // Load PayPal SDK dynamically then render button
        this.loadPayPalSdk()
          .then(() => this.renderPayPalButton())
          .catch((e) => {
            console.error('PayPal SDK failed to load', e);
            this.error = 'Failed to load PayPal. Please disable ad-blockers and try again.';
          });
      },
      error: (err) => {
        console.error('Error loading product:', err);
        this.error = 'Failed to load product';
        this.loading = false;
      }
    });
  }

  private loadPayPalSdk(): Promise<void> {
    return new Promise((resolve, reject) => {
      const w = window as any;
      if (w.paypal) {
        return resolve();
      }
      // Avoid loading twice
      if (document.getElementById('paypal-sdk')) {
        const check = () => (window as any).paypal ? resolve() : setTimeout(check, 50);
        return check();
      }
      const script = document.createElement('script');
      script.id = 'paypal-sdk';
      const params = new URLSearchParams({
        'client-id': environment.paypalClientId,
        components: 'buttons',
        vault: 'true',
        intent: 'subscription',
        'disable-funding': 'credit,card'
      });
      script.src = `https://www.paypal.com/sdk/js?${params.toString()}`;
      script.onload = () => resolve();
      script.onerror = () => reject(new Error('Failed to load PayPal SDK'));
      document.head.appendChild(script);
    });
  }

  renderPayPalButton(): void {
    if (this.paypalLoaded || !this.product) {
      return;
    }

    const currentUser = this.authService.getCurrentUser();
    if (!currentUser) {
      this.error = 'You must be logged in to purchase';
      return;
    }

    this.paypalLoaded = true;

    const buttonContainer = document.getElementById('paypal-button-container');
    if (!buttonContainer) {
      return;
    }

    const paypal = (window as any).paypal;

    paypal.Buttons({
      style: {
        shape: 'rect',
        color: 'gold',
        layout: 'vertical',
        label: 'subscribe',
        height: 55
      },
      createSubscription: (data: any, actions: any) => {
        return actions.subscription.create({
          plan_id: this.product!.paypal_plan_id,
          custom_id: `${currentUser.user_id}:${this.product!.id}`
        });
      },
      onApprove: (data: any, actions: any) => {
        console.log('Subscription approved:', data);
        
        // Activate subscription on backend
        this.storeService.activateSubscription(data.subscriptionID, this.product!.id).subscribe({
          next: (response) => {
            console.log('Subscription activated:', response);
            // Redirect back to store with success message
            this.router.navigate(['/store'], { 
              queryParams: { success: 'true', subscription_id: data.subscriptionID }
            });
          },
          error: (err) => {
            console.error('Failed to activate subscription:', err);
            this.error = 'Subscription created but failed to activate. Please contact support.';
          }
        });
      },
      onError: (err: any) => {
        console.error('PayPal error:', err);
        this.error = 'Payment failed. Please try again.';
      },
      onCancel: (data: any) => {
        console.log('Payment cancelled:', data);
        // Redirect back to store
        this.router.navigate(['/store']);
      }
    }).render('#paypal-button-container');
  }

  goBack(): void {
    this.router.navigate(['/store']);
  }

  formatPrice(cents: number): string {
    return (cents / 100).toFixed(2);
  }
}
