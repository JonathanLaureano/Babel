import { Component, OnDestroy, HostListener } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { Subject, debounceTime, takeUntil } from 'rxjs';
import { LibraryService } from '../../../services/library.service';
import { Series } from '../../../models/series';

@Component({
  selector: 'app-search',
  imports: [CommonModule, FormsModule],
  templateUrl: './search.html',
  styleUrl: './search.css',
  standalone: true,
})
export class SearchComponent implements OnDestroy {
  query = '';
  results: Series[] = [];
  loading = false;
  isOpen = false;
  private destroy$ = new Subject<void>();
  private searchSubject = new Subject<string>();

  constructor(
    private libraryService: LibraryService,
    private router: Router
  ) {
    this.searchSubject
      .pipe(debounceTime(300), takeUntil(this.destroy$))
      .subscribe((query) => this.performSearch(query));
  }

  onInputChange(): void {
    this.searchSubject.next(this.query);
  }

  performSearch(searchQuery: string): void {
    if (!searchQuery.trim()) {
      this.results = [];
      return;
    }

    this.loading = true;
    this.libraryService.getSeries(searchQuery).subscribe({
      next: (series: Series[]) => {
        this.results = series;
        this.loading = false;
      },
      error: (err: any) => {
        console.error('Failed to fetch series for search:', err);
        this.results = [];
        this.loading = false;
      }
    });
  }

  selectSeries(slug: string): void {
    this.router.navigate(['/series', slug]);
    this.query = '';
    this.results = [];
    this.isOpen = false;
  }

  toggleSearch(): void {
    this.isOpen = !this.isOpen;
    if (!this.isOpen) {
      this.query = '';
      this.results = [];
    }
  }

  closeSearch(): void {
    this.isOpen = false;
    this.query = '';
    this.results = [];
  }

  @HostListener('document:click', ['$event'])
  onClickOutside(event: MouseEvent): void {
    const target = event.target as HTMLElement;
    const searchContainer = target.closest('.search-container');
    
    if (!searchContainer && this.isOpen) {
      this.closeSearch();
    }
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }
}
