from datetime import datetime, timezone
import re

from flask import Blueprint, render_template, abort, request, send_from_directory, current_app
from sqlalchemy import func, or_

from extensions import db
from models import FeaturedProject, News, Product, ProductVideo, ServiceOffer, Subscriber

public_bp = Blueprint("public", __name__)

SERVICE_PAGES = {
    "website-development": {
        "name": "Website Development",
        "service_type": "Website design and development",
        "page_title": "Website Development in Nigeria | DeeCoder Technologies",
        "description": (
            "Professional website development for businesses, schools and organizations "
            "across Nigeria. Responsive websites planned around your audience and goals."
        ),
        "heading": "Website Development for Businesses and Organizations",
        "intro": (
            "A useful website helps people understand what you offer and how to take the "
            "next step. DeeCoder Technologies plans and builds responsive websites for "
            "businesses, schools, organizations, professionals and individuals."
        ),
        "sections": (
            {
                "heading": "A website shaped around your goals",
                "paragraphs": (
                    "We begin by understanding your audience, the information visitors need, "
                    "and the actions your website should support. That guides the page "
                    "structure, content priorities and visual direction.",
                    "Projects can include business websites, organization websites, service "
                    "pages, portfolios and other public-facing web experiences, with scope "
                    "agreed before work begins.",
                ),
            },
            {
                "heading": "Responsive design and clear navigation",
                "paragraphs": (
                    "Pages are planned to work across common screen sizes, with readable "
                    "content, clear navigation and calls to action that help visitors find "
                    "relevant information.",
                    "We review the agreed pages and functionality with you before launch "
                    "and provide a clear handover based on the project scope.",
                ),
            },
        ),
        "related": ("custom-software-development", "school-websites-portals"),
    },
    "custom-software-development": {
        "name": "Custom Software Development",
        "service_type": "Custom software and web application development",
        "page_title": "Custom Software Development in Nigeria | DeeCoder Technologies",
        "description": (
            "Custom software and web application development for Nigerian businesses, "
            "schools and organizations. Discuss your requirements with DeeCoder Technologies."
        ),
        "heading": "Custom Software and Web Application Development",
        "intro": (
            "When an off-the-shelf tool does not fit a process, a purpose-built digital "
            "product may be a better fit. We discuss the problem, users and requirements "
            "before recommending a software approach."
        ),
        "sections": (
            {
                "heading": "Software designed for a defined need",
                "paragraphs": (
                    "Work may include web applications, customer or student portals, "
                    "internal tools, APIs and digital products. Features and integrations "
                    "are selected according to the agreed project requirements.",
                    "We help turn a broad idea into a practical scope by identifying the "
                    "users, key tasks, information and workflows the software needs to support.",
                ),
            },
            {
                "heading": "Plan, build and review",
                "paragraphs": (
                    "The project proceeds through an agreed plan, implementation and review "
                    "with the client. Priorities, delivery stages, handover and any ongoing "
                    "support are clarified for each engagement.",
                    "API integration and workflow automation can be considered when they "
                    "fit the project and the systems involved.",
                ),
            },
        ),
        "related": ("website-development", "school-websites-portals"),
    },
    "ecommerce-development": {
        "name": "E-Commerce Development",
        "service_type": "E-commerce website development",
        "page_title": "E-Commerce Development in Nigeria | DeeCoder Technologies",
        "description": (
            "E-commerce website development for Nigerian businesses, with responsive "
            "storefronts, organized product information and clear customer journeys."
        ),
        "heading": "E-Commerce Website Development for Nigerian Businesses",
        "intro": (
            "An online store should make it straightforward for customers to discover "
            "products, understand the details and continue through the purchase journey. "
            "We build e-commerce websites and product experiences around those needs."
        ),
        "sections": (
            {
                "heading": "A storefront that is easy to explore",
                "paragraphs": (
                    "We plan product pages, categories and navigation so customers can "
                    "browse the information they need on mobile and desktop devices.",
                    "Visual design, product content and site structure are aligned with "
                    "your business and the customers you want to serve.",
                ),
            },
            {
                "heading": "Functionality agreed before development",
                "paragraphs": (
                    "Requirements such as checkout, payment services, delivery information "
                    "and inventory workflows are reviewed with you and included only when "
                    "they are part of the agreed scope.",
                    "We review the experience with you before launch and discuss suitable "
                    "maintenance or improvement options for the store.",
                ),
            },
        ),
        "related": ("website-development", "custom-software-development"),
    },
    "school-websites-portals": {
        "name": "School Websites and Student Portals",
        "service_type": "School website and student portal development",
        "page_title": "School Website Development in Nigeria | DeeCoder Technologies",
        "description": (
            "School website and student portal development for educational institutions "
            "across Nigeria, with clear school information and agreed online features."
        ),
        "heading": "School Websites and Student Portals",
        "intro": (
            "Schools need a clear online place to present essential information and, where "
            "required, provide useful digital services to their communities. DeeCoder "
            "Technologies develops school websites and student portals based on each "
            "institution's goals and agreed scope."
        ),
        "sections": (
            {
                "heading": "Clear information for students and families",
                "paragraphs": (
                    "A school website can organize details such as the school's programs, "
                    "admissions information, announcements and contact channels in a way "
                    "that is easy to browse.",
                    "Page structure and content are planned with the school's audience, "
                    "communication needs and existing materials in mind.",
                ),
            },
            {
                "heading": "Portals based on school requirements",
                "paragraphs": (
                    "Student portals and other educational features are scoped with the "
                    "school before development. The functions included depend on the "
                    "institution's needs and the project agreement.",
                    "We discuss access, content ownership, handover and any ongoing support "
                    "as part of planning the project.",
                ),
            },
        ),
        "related": ("website-development", "custom-software-development"),
    },
    "website-maintenance-support": {
        "name": "Website Maintenance and Support",
        "service_type": "Website maintenance and technical support",
        "page_title": "Website Maintenance in Nigeria | DeeCoder Technologies",
        "description": (
            "Website maintenance, updates, bug fixes and technical support for businesses "
            "and organizations across Nigeria, scoped to your website and needs."
        ),
        "heading": "Website Maintenance and Technical Support",
        "intro": (
            "Websites and digital products need attention as content, requirements and "
            "technology change. We help clients plan maintenance and technical improvements "
            "for existing websites and digital products."
        ),
        "sections": (
            {
                "heading": "Practical help for existing websites",
                "paragraphs": (
                    "Depending on the website and agreed scope, support may include content "
                    "and functionality updates, bug fixes, troubleshooting and performance "
                    "checks.",
                    "We first review the issue or requested change, explain the available "
                    "options and agree on the work before proceeding.",
                ),
            },
            {
                "heading": "Support with clear expectations",
                "paragraphs": (
                    "Each engagement defines the work covered, how requests are handled and "
                    "any response or monitoring arrangements. Ongoing support is agreed "
                    "separately rather than assumed.",
                    "If you are unsure what your site needs, contact us with its current "
                    "issues and goals so we can discuss an appropriate next step.",
                ),
            },
        ),
        "related": ("website-development", "custom-software-development"),
    },
}


@public_bp.route("/uploads/<path:filename>")
def uploaded_file(filename):
    """Serve user-uploaded news/product images (stored outside static/)."""
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)


@public_bp.route("/")
def home():
    service_offers = ServiceOffer.query.filter_by(active=True).order_by(ServiceOffer.display_order, ServiceOffer.id).all()
    featured_projects = (
        FeaturedProject.query.filter_by(active=True)
        .order_by(FeaturedProject.display_order, FeaturedProject.id)
        .limit(3)
        .all()
    )
    latest_news = (
        News.query.filter_by(published=True)
        .order_by(News.published_at.desc(), News.created_at.desc())
        .limit(3)
        .all()
    )
    featured_products = (
        Product.query.filter_by(published=True, featured=True)
        .order_by(Product.created_at.desc())
        .limit(3)
        .all()
    )
    product_videos = (
        ProductVideo.query.order_by(ProductVideo.created_at.desc(), ProductVideo.id.desc())
        .limit(3)
        .all()
    )
    if len(featured_products) < 3:
        # Fall back to the latest published products if not enough are featured
        extra = (
            Product.query.filter_by(published=True)
            .order_by(Product.created_at.desc())
            .limit(3)
            .all()
        )
        seen_ids = {p.id for p in featured_products}
        for p in extra:
            if p.id not in seen_ids:
                featured_products.append(p)
            if len(featured_products) >= 3:
                break

    return render_template(
        "index.html",
        latest_news=latest_news,
        featured_products=featured_products,
        product_videos=product_videos,
        service_offers=service_offers,
        featured_projects=featured_projects,
        service_pages=SERVICE_PAGES,
    )


@public_bp.route("/services/<service_slug>")
def service_detail(service_slug):
    service = SERVICE_PAGES.get(service_slug)
    if not service:
        abort(404)

    service_schema = {
        "@context": "https://schema.org",
        "@type": "Service",
        "name": service["name"],
        "serviceType": service["service_type"],
        "description": service["description"],
        "provider": {
            "@type": "Organization",
            "name": "DeeCoder Technologies",
        },
        "areaServed": {
            "@type": "Country",
            "name": "Nigeria",
        },
    }
    related_services = {
        slug: SERVICE_PAGES[slug]
        for slug in service["related"]
    }
    return render_template(
        "service_detail.html",
        service=service,
        service_slug=service_slug,
        service_schema=service_schema,
        related_services=related_services,
    )


@public_bp.route("/about")
def about():
    return render_template("about.html")


@public_bp.route("/contact")
def contact():
    return render_template("contact.html")


@public_bp.route("/terms")
def terms():
    return render_template("terms.html")


@public_bp.route("/privacy")
def privacy():
    return render_template("privacy.html")


@public_bp.route("/news")
def news_list():
    page = request.args.get("page", 1, type=int)
    search_query = request.args.get("q", "", type=str).strip()[:100]
    query = News.query.filter_by(published=True)
    if search_query:
        search_pattern = f"%{search_query}%"
        query = query.filter(
            or_(
                News.title.ilike(search_pattern),
                News.summary.ilike(search_pattern),
                News.content.ilike(search_pattern),
                News.author.ilike(search_pattern),
            )
        )
    pagination = query.order_by(News.published_at.desc(), News.created_at.desc()).paginate(
        page=page, per_page=9, error_out=False
    )
    return render_template(
        "news.html",
        pagination=pagination,
        articles=pagination.items,
        search_query=search_query,
    )


@public_bp.route("/news/<slug>")
def news_detail(slug):
    article = News.query.filter_by(slug=slug, published=True).first()
    if not article:
        abort(404)
    publication_date = func.coalesce(News.published_at, News.created_at)
    article_date = article.published_at or article.created_at
    newer_article = (
        News.query.filter(
            News.published.is_(True),
            or_(
                publication_date > article_date,
                (publication_date == article_date) & (News.id > article.id),
            ),
        )
        .order_by(publication_date.asc(), News.id.asc())
        .first()
    )
    older_article = (
        News.query.filter(
            News.published.is_(True),
            or_(
                publication_date < article_date,
                (publication_date == article_date) & (News.id < article.id),
            ),
        )
        .order_by(publication_date.desc(), News.id.desc())
        .first()
    )
    related = (
        News.query.filter(News.published.is_(True), News.id != article.id)
        .order_by(publication_date.desc(), News.id.desc())
        .limit(3)
        .all()
    )
    word_count = len(re.sub(r"<[^>]+>", " ", article.content or "").split())
    reading_minutes = max(1, (word_count + 219) // 220)
    return render_template(
        "article.html",
        article=article,
        related=related,
        newer_article=newer_article,
        older_article=older_article,
        reading_minutes=reading_minutes,
    )


@public_bp.route("/projects")
def projects_list():
    page = request.args.get("page", 1, type=int)
    pagination = (
        FeaturedProject.query.filter_by(active=True)
        .order_by(FeaturedProject.display_order, FeaturedProject.id)
        .paginate(page=page, per_page=9, error_out=False)
    )
    return render_template(
        "projects.html",
        pagination=pagination,
        projects=pagination.items,
    )


@public_bp.route("/products")
def products_list():
    page = request.args.get("page", 1, type=int)
    category = request.args.get("category")
    query = Product.query.filter_by(published=True)
    if category:
        query = query.filter_by(category=category)
    pagination = query.order_by(Product.created_at.desc()).paginate(page=page, per_page=9, error_out=False)

    categories = [
        c[0]
        for c in db.session.query(Product.category)
        .filter(Product.published.is_(True), Product.category.isnot(None))
        .distinct()
        .all()
    ]
    return render_template(
        "products.html",
        pagination=pagination,
        products=pagination.items,
        categories=categories,
        active_category=category,
    )


@public_bp.route("/videos")
def video_list():
    page = request.args.get("page", 1, type=int)
    pagination = (
        ProductVideo.query.order_by(ProductVideo.created_at.desc(), ProductVideo.id.desc())
        .paginate(page=page, per_page=9, error_out=False)
    )
    return render_template(
        "videos.html",
        pagination=pagination,
        videos=pagination.items,
    )


@public_bp.route("/products/<slug>")
def product_detail(slug):
    product = Product.query.filter_by(slug=slug, published=True).first()
    if not product:
        abort(404)
    related = (
        Product.query.filter(
            Product.published.is_(True),
            Product.id != product.id,
            Product.category == product.category,
        )
        .order_by(Product.created_at.desc(), Product.id.desc())
        .limit(3)
        .all()
    )
    return render_template("product.html", product=product, related=related)


@public_bp.route("/unsubscribe/<token>")
def unsubscribe(token):
    subscriber = Subscriber.query.filter_by(unsubscribe_token=token).first()
    if subscriber and subscriber.subscribed:
        subscriber.subscribed = False
        subscriber.unsubscribed_at = datetime.now(timezone.utc)
        db.session.commit()
    return render_template("unsubscribe.html", success=bool(subscriber))
