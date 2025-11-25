import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-star-rating',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './star-rating.html',
  styleUrl: './star-rating.css'
})
export class StarRatingComponent {
  @Input() rating: number = 0;
  @Input() showValue: boolean = true;
  stars: number[] = [];

  ngOnChanges(): void {
    this.updateStars();
  }

  ngOnInit(): void {
    this.updateStars();
  }

  private updateStars(): void {
    this.stars = [];
    for (let i = 0; i < 5; i++) {
      if (this.rating >= i + 1) {
        this.stars.push(100);
      } else if (this.rating > i) {
        this.stars.push((this.rating - i) * 100);
      } else {
        this.stars.push(0);
      }
    }
  }
}
