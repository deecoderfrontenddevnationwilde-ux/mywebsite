document.addEventListener('DOMContentLoaded', () => {
    const nav = document.querySelector('.nav');
    if (nav) {
        const updateNav = () => nav.classList.toggle('is-scrolled', window.scrollY > 24);
        window.addEventListener('scroll', updateNav, { passive: true });
        updateNav();
    }

    const cards = [
        '.service-card', '.mv-card', '.value-card', '.bio-card', '.skill-cat',
        '.stat-box', '.process-card', '.project-card', '.price-card',
        '.testimonial-card', '.faq-item', '.contact-info', '.contact-form',
        '.product-video-card', '.detail-info-card', '.editorial-card'
    ].join(',');
    const headings = [
        '.section-head h2', '.section-head p', '.content-detail-heading',
        '.legal-heading', '.detail-related-heading', '.error-page'
    ].join(',');
    const content = [
        '.content-detail-page > .container > section',
        '.detail-article-nav', '.detail-related', '.news-search',
        '.pagination', '.empty-state', '.contact-page-grid > *',
        '.legal-content > section', '.legal-content > p:first-child',
        '.cap-table', '.tech-strip'
    ].join(',');
    const revealSelector = `.reveal, ${cards}, ${headings}, ${content}`;
    const revealItems = Array.from(document.querySelectorAll(revealSelector));
    const images = Array.from(document.querySelectorAll('main img, .hero-visual img'))
        .filter(image => !image.closest('.nav-brand'));

    const setContentVisible = () => {
        revealItems.forEach(element => element.classList.add('visible', 'is-visible'));
        document.querySelectorAll('.skill-cat').forEach(element => element.classList.add('revealed'));
        images.forEach(image => image.classList.add('is-visible'));
    };

    const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
    if (!('IntersectionObserver' in window)) {
        setContentVisible();
        return;
    }

    let revealObserver = null;
    const heroElements = [
        ['.hero:not(.page-hero) .hero-badge', 60],
        ['.hero:not(.page-hero) h1', 140],
        ['.hero:not(.page-hero) p', 220],
        ['.hero:not(.page-hero) .hero-actions', 320],
        ['.page-hero .section-head > *', 100]
    ];
    const staggerGroups = [
        '.services-grid', '.projects-grid', '.pricing-grid', '.stats-grid',
        '.values-grid', '.mv-grid', '.process-grid', '.testimonials-grid',
        '.faq-list', '.product-video-grid', '.skills-grid', '.contact-grid'
    ];

    const enableMotion = () => {
        revealItems.forEach(element => {
            element.classList.remove('is-visible');
            element.classList.add('motion-reveal');
        });
        images.forEach(image => {
            image.classList.remove('is-visible');
            image.classList.add('motion-image');
        });

        heroElements.forEach(([selector, delay]) => {
            document.querySelectorAll(selector).forEach(element => {
                element.classList.add('motion-enter');
                element.style.setProperty('--motion-delay', `${delay}ms`);
            });
        });

        revealItems.forEach(element => {
            if (element.matches('.content-detail-figure, .detail-related-heading')) {
                element.classList.add('motion-from-right');
            } else if (element.matches('.section-head h2, .section-head p, .content-detail-heading, .legal-heading')) {
                const sectionIndex = Array.from(document.querySelectorAll('.section-head, .content-detail-heading, .legal-heading'))
                    .indexOf(element.closest('.section-head, .content-detail-heading, .legal-heading'));
                element.classList.add(sectionIndex % 2 ? 'motion-from-right' : 'motion-from-left');
            }
        });

        staggerGroups.forEach(selector => {
            document.querySelectorAll(selector).forEach(group => {
                Array.from(group.children)
                    .filter(item => item.matches(revealSelector))
                    .forEach((item, index) => {
                        item.style.setProperty('--motion-delay', `${Math.min(index, 6) * 85}ms`);
                    });
            });
        });

        if (!revealObserver) {
            revealObserver = new IntersectionObserver(entries => {
                entries.forEach(entry => {
                    entry.target.classList.toggle('is-visible', entry.isIntersecting);
                });
            }, { threshold: 0.06, rootMargin: '0px 0px -7% 0px' });
        }
        revealObserver.disconnect();
        revealItems.forEach(element => revealObserver.observe(element));
        images.forEach(image => revealObserver.observe(image));
        document.body.classList.add('motion-ready');
    };

    const syncMotionPreference = () => enableMotion();

    syncMotionPreference();
    if (typeof motionPreference.addEventListener === 'function') {
        motionPreference.addEventListener('change', syncMotionPreference);
    } else if (typeof motionPreference.addListener === 'function') {
        motionPreference.addListener(syncMotionPreference);
    }
});
