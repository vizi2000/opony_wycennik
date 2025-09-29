/**
 * Europony Products JavaScript
 */

jQuery(document).ready(function($) {
    'use strict';
    
    // Initialize products functionality
    initProducts();
    
    function initProducts() {
        // Add loading states
        addLoadingStates();
        
        // Add filter functionality
        initFilters();
        
        // Add search functionality
        initSearch();
        
        // Add lazy loading for images
        initLazyLoading();
        
        // Add smooth scrolling for product cards
        initSmoothScrolling();
    }
    
    function addLoadingStates() {
        // Add loading animation to product cards
        $('.europony-product-card').each(function() {
            var $card = $(this);
            var $img = $card.find('.product-image img');
            
            $img.on('load', function() {
                $card.addClass('loaded');
            });
            
            // Add loading class initially
            $card.addClass('loading');
        });
    }
    
    function initFilters() {
        // Category filter
        $('#category-filter').on('change', function() {
            var selectedCategory = $(this).val();
            filterProducts('category', selectedCategory);
        });
        
        // Price range filter
        $('#price-filter').on('change', function() {
            var priceRange = $(this).val();
            filterProducts('price', priceRange);
        });
        
        // Availability filter
        $('#availability-filter').on('change', function() {
            var availability = $(this).val();
            filterProducts('availability', availability);
        });
    }
    
    function initSearch() {
        var $searchInput = $('#product-search');
        var searchTimeout;
        
        $searchInput.on('input', function() {
            var query = $(this).val().toLowerCase();
            
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(function() {
                searchProducts(query);
            }, 300);
        });
    }
    
    function filterProducts(filterType, filterValue) {
        var $products = $('.europony-product-card');
        var visibleCount = 0;
        
        $products.each(function() {
            var $product = $(this);
            var show = true;
            
            // Category filter
            if (filterType === 'category' && filterValue !== '') {
                var category = $product.find('.product-category').text().toLowerCase();
                if (category.indexOf(filterValue.toLowerCase()) === -1) {
                    show = false;
                }
            }
            
            // Price filter
            if (filterType === 'price' && filterValue !== '') {
                var price = parseFloat($product.find('.discounted-price').text().replace(/[^\d.,]/g, '').replace(',', '.'));
                var priceRange = filterValue.split('-');
                var minPrice = parseFloat(priceRange[0]);
                var maxPrice = parseFloat(priceRange[1]);
                
                if (price < minPrice || price > maxPrice) {
                    show = false;
                }
            }
            
            // Availability filter
            if (filterType === 'availability' && filterValue !== '') {
                var availability = $product.data('availability');
                if (availability !== filterValue) {
                    show = false;
                }
            }
            
            if (show) {
                $product.fadeIn(300);
                visibleCount++;
            } else {
                $product.fadeOut(300);
            }
        });
        
        updateStats(visibleCount);
    }
    
    function searchProducts(query) {
        var $products = $('.europony-product-card');
        var visibleCount = 0;
        
        $products.each(function() {
            var $product = $(this);
            var title = $product.find('.product-title').text().toLowerCase();
            var category = $product.find('.product-category').text().toLowerCase();
            
            if (title.indexOf(query) !== -1 || category.indexOf(query) !== -1 || query === '') {
                $product.fadeIn(300);
                visibleCount++;
            } else {
                $product.fadeOut(300);
            }
        });
        
        updateStats(visibleCount);
    }
    
    function updateStats(visibleCount) {
        $('.stats-number').text(visibleCount);
        
        if (visibleCount === 0) {
            showEmptyState();
        } else {
            hideEmptyState();
        }
    }
    
    function showEmptyState() {
        if ($('.europony-products-empty').length === 0) {
            $('.europony-products-grid').after(
                '<div class="europony-products-empty">' +
                '<h3>Nie znaleziono produktów</h3>' +
                '<p>Spróbuj zmienić kryteria wyszukiwania lub filtry</p>' +
                '</div>'
            );
        }
    }
    
    function hideEmptyState() {
        $('.europony-products-empty').remove();
    }
    
    function initLazyLoading() {
        // Simple lazy loading implementation
        if ('IntersectionObserver' in window) {
            var imageObserver = new IntersectionObserver(function(entries, observer) {
                entries.forEach(function(entry) {
                    if (entry.isIntersecting) {
                        var img = entry.target;
                        img.src = img.dataset.src;
                        img.classList.remove('lazy');
                        imageObserver.unobserve(img);
                    }
                });
            });
            
            $('.europony-product-card img[data-src]').each(function() {
                imageObserver.observe(this);
            });
        }
    }
    
    function initSmoothScrolling() {
        // Smooth scroll to products section
        $('a[href^="#products"]').on('click', function(e) {
            e.preventDefault();
            var target = $($(this).attr('href'));
            if (target.length) {
                $('html, body').animate({
                    scrollTop: target.offset().top - 100
                }, 800);
            }
        });
    }
    
    // Add to cart functionality (placeholder)
    $('.btn-primary').on('click', function(e) {
        var $btn = $(this);
        var originalText = $btn.text();
        
        // Add loading state
        $btn.text('Przekierowuję...').prop('disabled', true);
        
        // Simulate loading
        setTimeout(function() {
            $btn.text(originalText).prop('disabled', false);
        }, 1000);
    });
    
    // Add hover effects
    $('.europony-product-card').hover(
        function() {
            $(this).find('.product-image').addClass('hovered');
        },
        function() {
            $(this).find('.product-image').removeClass('hovered');
        }
    );
    
    // Add click tracking
    $('.europony-product-card').on('click', function() {
        var productTitle = $(this).find('.product-title').text();
        
        // Track product view (placeholder for analytics)
        if (typeof gtag !== 'undefined') {
            gtag('event', 'product_view', {
                'product_name': productTitle
            });
        }
    });
    
    // Initialize tooltips
    $('[data-tooltip]').each(function() {
        var $this = $(this);
        var tooltipText = $this.data('tooltip');
        
        $this.on('mouseenter', function() {
            var tooltip = $('<div class="tooltip">' + tooltipText + '</div>');
            $('body').append(tooltip);
            
            var offset = $this.offset();
            tooltip.css({
                position: 'absolute',
                top: offset.top - tooltip.outerHeight() - 10,
                left: offset.left + ($this.outerWidth() / 2) - (tooltip.outerWidth() / 2),
                background: 'rgba(0, 0, 0, 0.8)',
                color: 'white',
                padding: '8px 12px',
                borderRadius: '4px',
                fontSize: '0.9rem',
                zIndex: 1000,
                pointerEvents: 'none'
            });
        });
        
        $this.on('mouseleave', function() {
            $('.tooltip').remove();
        });
    });
    
    // Add keyboard navigation
    $('.europony-product-card').attr('tabindex', '0');
    
    $('.europony-product-card').on('keydown', function(e) {
        if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            $(this).find('.btn-primary')[0].click();
        }
    });
    
    // Add responsive behavior
    function handleResize() {
        var windowWidth = $(window).width();
        
        if (windowWidth < 768) {
            $('.europony-products-grid').addClass('mobile');
        } else {
            $('.europony-products-grid').removeClass('mobile');
        }
    }
    
    $(window).on('resize', handleResize);
    handleResize(); // Initial call
});

// Add CSS for loading states
jQuery(document).ready(function($) {
    $('<style>')
        .prop('type', 'text/css')
        .html(`
            .europony-product-card.loading {
                opacity: 0.7;
            }
            
            .europony-product-card.loaded {
                opacity: 1;
                animation: fadeInUp 0.6s ease-out;
            }
            
            @keyframes fadeInUp {
                from {
                    opacity: 0;
                    transform: translateY(30px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }
            
            .product-image.hovered img {
                transform: scale(1.1);
            }
            
            .tooltip {
                position: absolute;
                background: rgba(0, 0, 0, 0.8);
                color: white;
                padding: 8px 12px;
                border-radius: 4px;
                font-size: 0.9rem;
                z-index: 1000;
                pointer-events: none;
                white-space: nowrap;
            }
            
            .europony-products-grid.mobile .europony-product-card {
                margin-bottom: 20px;
            }
        `)
        .appendTo('head');
});
