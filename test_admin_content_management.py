import io
import os
import tempfile
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

from app import create_app
from config import Config
from extensions import db
from models import AdminUser, FeaturedProject, News, Product, Subscriber


class AdminContentManagementTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "content.sqlite3")
        self.upload_folder = os.path.join(self.temp_dir.name, "uploads")

        class TestConfig(Config):
            TESTING = True
            WTF_CSRF_ENABLED = False
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{self.database_path}"
            UPLOAD_FOLDER = self.upload_folder
            MAX_UPLOAD_MB = 1

        self.app = create_app(TestConfig)
        with self.app.app_context():
            db.create_all()
            admin = AdminUser(username="content-admin", email="content-admin@example.com")
            admin.set_password("test-password")
            db.session.add(admin)
            db.session.commit()
            self.admin_id = admin.id
        self.client = self.app.test_client()
        self.login()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
        self.temp_dir.cleanup()

    def login(self):
        with self.client.session_transaction() as session:
            session["admin_id"] = self.admin_id

    @staticmethod
    def valid_image(name="cover.png"):
        return (io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"image-data"), name)

    def test_admin_content_pages_render_premium_upload_and_management_controls(self):
        expected_form_markers = {
            "/admin/projects/new": (
                b"Project information",
                b"Live project URL",
                b"Drop a cover image here",
                b"CARD PREVIEW",
                b"Active on public website",
            ),
            "/admin/products/new": (
                b"Product information",
                b"Price (USD)",
                b"Availability",
                b"Drop an image or browse",
                b"Published",
                b"CARD PREVIEW",
            ),
            "/admin/news/new": (
                b"ARTICLE CONTENT",
                b"Full article content",
                b"ARTICLE PREVIEW",
                b"Publish article",
                b"Drop a cover image here",
            ),
        }
        for route, markers in expected_form_markers.items():
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200)
                for marker in markers:
                    self.assertIn(marker, response.data)
                self.assertIn(b"data-content-upload-progress", response.data)
                self.assertIn(b"Ready to save", response.data)
                self.assertIn(b"admin.css?v=20261016-message-center-v2", response.data)
                self.assertIn(b"admin.js?v=20261010-content-management", response.data)

        for route in ("/admin/projects", "/admin/products", "/admin/news"):
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"data-content-search", response.data)
                self.assertIn(b"content-library-grid", response.data)

    def test_projects_products_and_news_use_existing_crud_and_upload_backend(self):
        project_response = self.client.post(
            "/admin/projects/new",
            data={
                "title": "Portfolio project",
                "short_description": "A project card summary.",
                "description": "Full project story.",
                "category": "Web",
                "project_url": "https://example.com",
                "github_url": "https://github.com/example/project",
                "display_order": "2",
                "active": "on",
                "image": self.valid_image(),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(project_response.status_code, 302)
        product_response = self.client.post(
            "/admin/products/new",
            data={
                "name": "Catalog product",
                "short_description": "A product card summary.",
                "description": "Product details.",
                "price": "19.95",
                "category": "Template",
                "stock_status": "out_of_stock",
                "featured": "on",
                "published": "on",
                "image": self.valid_image("product.png"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(product_response.status_code, 302)
        news_response = self.client.post(
            "/admin/news/new",
            data={
                "title": "Newsroom article",
                "summary": "A concise news summary.",
                "content": "<p>Article content.</p>",
                "author": "Editor",
                "featured_image": self.valid_image("news.png"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(news_response.status_code, 302)

        with self.app.app_context():
            project = FeaturedProject.query.one()
            product = Product.query.one()
            article = News.query.one()
            self.assertTrue(project.active)
            self.assertEqual(project.project_url, "https://example.com")
            self.assertTrue(os.path.isfile(os.path.join(self.upload_folder, project.image)))
            self.assertTrue(product.published)
            self.assertTrue(product.featured)
            self.assertEqual(product.stock_status, "out_of_stock")
            self.assertEqual(str(product.price), "19.95")
            self.assertTrue(os.path.isfile(os.path.join(self.upload_folder, product.image)))
            self.assertFalse(article.published)
            self.assertEqual(article.author, "Editor")
            self.assertTrue(os.path.isfile(os.path.join(self.upload_folder, article.featured_image)))
            project_id, product_id, article_id = project.id, product.id, article.id

        self.assertIn(b"Portfolio project", self.client.get("/admin/projects").data)
        self.assertIn(b"Catalog product", self.client.get("/admin/products").data)
        self.assertIn(b"Newsroom article", self.client.get("/admin/news").data)
        self.assertEqual(self.client.get(f"/admin/projects/{project_id}/edit").status_code, 200)
        self.assertEqual(self.client.get(f"/admin/products/{product_id}/edit").status_code, 200)
        self.assertEqual(self.client.get(f"/admin/news/{article_id}/edit").status_code, 200)

        project_update = self.client.post(
            f"/admin/projects/{project_id}/edit",
            data={
                "title": "Portfolio project",
                "short_description": "Updated project card summary.",
                "display_order": "3",
            },
        )
        product_update = self.client.post(
            f"/admin/products/{product_id}/edit",
            data={
                "name": "Catalog product",
                "description": "Updated product details.",
                "stock_status": "in_stock",
            },
        )
        news_publish = self.client.post(
            f"/admin/news/{article_id}/edit",
            data={
                "title": "Newsroom article",
                "summary": "Updated news summary.",
                "content": "<p>Updated article content.</p>",
                "published": "on",
            },
        )
        self.assertEqual(project_update.status_code, 302)
        self.assertEqual(product_update.status_code, 302)
        self.assertEqual(news_publish.status_code, 302)
        with self.app.app_context():
            self.assertFalse(db.session.get(FeaturedProject, project_id).active)
            updated_product = db.session.get(Product, product_id)
            self.assertEqual(updated_product.stock_status, "in_stock")
            self.assertFalse(updated_product.published)
            self.assertTrue(db.session.get(News, article_id).published)

        news_unpublish = self.client.post(
            f"/admin/news/{article_id}/edit",
            data={
                "title": "Newsroom article",
                "summary": "Updated news summary.",
                "content": "<p>Updated article content.</p>",
            },
        )
        self.assertEqual(news_unpublish.status_code, 302)
        with self.app.app_context():
            self.assertFalse(db.session.get(News, article_id).published)

    def test_published_plain_text_article_preserves_paragraphs_and_line_breaks(self):
        content = (
            "Our logo represents our commitment to innovation, creativity, "
            "professionalism, and transforming ideas into digital solutions.\r\n\r\n"
            "As we continue to grow, we are focused on building a brand that our "
            "clients can recognize, trust, and proudly associate with quality technology services.\r\n\r\n"
            "💻 What We Do\r\n\r\n"
            "Professional Website Development\r\n"
            "School Websites and Student Portals\r\n"
            "E-commerce Websites\r\n"
            "Custom Web Applications\r\n"
            "Business Digital Solutions"
        )
        response = self.client.post(
            "/admin/news/new",
            data={
                "title": "Formatting Preservation Story",
                "summary": "A story used to verify publishing format.",
                "content": content,
                "author": "Editor",
                "published": "on",
            },
        )
        self.assertEqual(response.status_code, 302)

        with self.app.app_context():
            article = News.query.filter_by(title="Formatting Preservation Story").one()
            self.assertTrue(article.published)
            self.assertEqual(article.content, content)
            article_id = article.id
            slug = article.slug

        edit_response = self.client.get(f"/admin/news/{article_id}/edit")
        editor = BeautifulSoup(edit_response.data, "html.parser")
        self.assertEqual(editor.find("textarea", id="content").get_text(), content)

        public_response = self.client.get(f"/news/{slug}")
        self.assertEqual(public_response.status_code, 200)
        public_page = BeautifulSoup(public_response.data, "html.parser")
        article_body = public_page.select_one(".detail-content")
        paragraphs = article_body.find_all("p", recursive=False)
        self.assertEqual(
            [paragraph.get_text(separator="\n", strip=True) for paragraph in paragraphs],
            [
                "Our logo represents our commitment to innovation, creativity, professionalism, and transforming ideas into digital solutions.",
                "As we continue to grow, we are focused on building a brand that our clients can recognize, trust, and proudly associate with quality technology services.",
                "💻 What We Do",
                "Professional Website Development\nSchool Websites and Student Portals\nE-commerce Websites\nCustom Web Applications\nBusiness Digital Solutions",
            ],
        )

        api_response = self.client.get(f"/api/news/{slug}")
        self.assertEqual(api_response.status_code, 200)
        self.assertIn("<p>💻 What We Do</p>", api_response.json["content"])
        self.assertIn("<br>", api_response.json["content"])

    def test_published_rich_content_keeps_formatting_and_removes_unsafe_markup(self):
        content = (
            '<h2>💻 What We Do</h2><p onclick="alert(1)">Professional '
            '<strong>website development</strong> with <em>accessible</em> formatting. '
            '<a href="javascript:alert(1)" target="_blank">Read more</a></p>'
            "<ul><li>School websites</li><li>E-commerce websites</li></ul>"
            "<script>alert('unsafe')</script>"
        )
        response = self.client.post(
            "/admin/news/new",
            data={
                "title": "Rich Formatting Story",
                "summary": "A rich story used to verify safe publishing.",
                "content": content,
                "published": "on",
            },
        )
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            article = News.query.filter_by(title="Rich Formatting Story").one()
            self.assertEqual(article.content, content)
            slug = article.slug

        public_response = self.client.get(f"/news/{slug}")
        public_page = BeautifulSoup(public_response.data, "html.parser")
        article_body = public_page.select_one(".detail-content")
        self.assertEqual(article_body.h2.get_text(), "💻 What We Do")
        self.assertIsNotNone(article_body.strong)
        self.assertIsNotNone(article_body.em)
        self.assertEqual(len(article_body.select("ul > li")), 2)
        self.assertNotIn("onclick", str(article_body))
        self.assertNotIn("javascript:", str(article_body))
        self.assertIsNone(article_body.script)
        self.assertNotIn("unsafe", article_body.get_text())

        api_content = self.client.get(f"/api/news/{slug}").json["content"]
        self.assertIn("<h2>", api_content)
        self.assertNotIn("javascript:", api_content)
        self.assertNotIn("<script", api_content)

    def test_published_product_description_preserves_newlines_on_page_and_api(self):
        description = "First product paragraph.\n\nSecond product paragraph."
        response = self.client.post(
            "/admin/products/new",
            data={
                "name": "Multiline Product",
                "description": description,
                "price": "12.00",
                "published": "on",
            },
        )
        self.assertEqual(response.status_code, 302)

        public_response = self.client.get("/products/multiline-product")
        self.assertEqual(public_response.status_code, 200)
        public_page = BeautifulSoup(public_response.data, "html.parser")
        paragraphs = public_page.select(".detail-content > p")
        self.assertEqual(
            [paragraph.get_text(strip=True) for paragraph in paragraphs],
            ["First product paragraph.", "Second product paragraph."],
        )

        api_response = self.client.get("/api/products/multiline-product")
        self.assertEqual(api_response.status_code, 200)
        self.assertIn("<p>First product paragraph.</p>", api_response.json["description"])
        self.assertIn("<p>Second product paragraph.</p>", api_response.json["description"])

    def test_invalid_project_request_renders_validation_instead_of_crashing(self):
        response = self.client.post(
            "/admin/projects/new",
            data={"title": "", "short_description": ""},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Title and short description are required.", response.data)
        with self.app.app_context():
            self.assertEqual(FeaturedProject.query.count(), 0)

        oversized_image = self.client.post(
            "/admin/projects/new",
            data={
                "title": "Oversized cover project",
                "short_description": "Project summary.",
                "image": (io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"x" * (1024 * 1024)), "cover.png"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(oversized_image.status_code, 200)
        self.assertIn(b"image exceeds the image upload limit", oversized_image.data)
        with self.app.app_context():
            self.assertEqual(FeaturedProject.query.count(), 0)

        invalid_image = self.client.post(
            "/admin/projects/new",
            data={
                "title": "Bad cover project",
                "short_description": "Project summary.",
                "image": (io.BytesIO(b"not an image"), "cover.png"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(invalid_image.status_code, 200)
        self.assertIn(b"does not look like a valid image", invalid_image.data)
        with self.app.app_context():
            self.assertEqual(FeaturedProject.query.count(), 0)

    def test_content_management_routes_remain_admin_only(self):
        self.client.get("/admin/logout")
        for route in (
            "/admin/projects",
            "/admin/projects/new",
            "/admin/products",
            "/admin/products/new",
            "/admin/news",
            "/admin/news/new",
        ):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 302)

    def test_subscriber_notifications_require_active_recipients_and_retry_failures(self):
        from routes.admin import (
            _maybe_notify_subscribers_of_news,
            _maybe_notify_subscribers_of_product,
        )

        with self.app.app_context():
            article = News(
                title="Subscriber update",
                slug="subscriber-update",
                summary="An update for subscribers.",
                content="Article content.",
                published=True,
            )
            product = Product(
                name="Subscriber product",
                slug="subscriber-product",
                description="Product details.",
                published=True,
                notify_on_publish=True,
            )
            db.session.add_all([article, product])
            db.session.commit()

            self.assertEqual(_maybe_notify_subscribers_of_news(article), "no_subscribers")
            self.assertEqual(_maybe_notify_subscribers_of_product(product), "no_subscribers")
            self.assertFalse(article.notification_sent)
            self.assertFalse(product.notification_sent)

            active_subscribers = [
                Subscriber(email="first@example.com", subscribed=True),
                Subscriber(email="second@example.com", subscribed=True),
            ]
            inactive_subscriber = Subscriber(email="unsubscribed@example.com", subscribed=False)
            db.session.add_all([*active_subscribers, inactive_subscriber])
            db.session.commit()

            with (
                patch("routes.admin.send_new_news_notification", return_value=False) as send_news,
                patch("services.email_service.send_email", return_value=False) as send_product,
            ):
                self.assertEqual(_maybe_notify_subscribers_of_news(article), "failed")
                self.assertEqual(_maybe_notify_subscribers_of_product(product), "failed")
            self.assertEqual(send_news.call_count, 2)
            self.assertEqual(send_product.call_count, 2)
            self.assertFalse(article.notification_sent)
            self.assertFalse(product.notification_sent)

            with (
                patch("routes.admin.send_new_news_notification", return_value=True) as send_news,
                patch("services.email_service.send_email", return_value=True) as send_product,
            ):
                self.assertEqual(_maybe_notify_subscribers_of_news(article), "sent")
                self.assertEqual(_maybe_notify_subscribers_of_product(product), "sent")

            self.assertEqual(
                {call.args[0].email for call in send_news.call_args_list},
                {"first@example.com", "second@example.com"},
            )
            self.assertEqual(
                {call.args[0] for call in send_product.call_args_list},
                {"first@example.com", "second@example.com"},
            )
            self.assertTrue(article.notification_sent)
            self.assertTrue(product.notification_sent)

    def test_publishing_without_subscribers_surfaces_notification_status(self):
        news_response = self.client.post(
            "/admin/news/new",
            data={
                "title": "No subscriber news",
                "summary": "A test article.",
                "content": "Article content.",
                "published": "on",
            },
            follow_redirects=True,
        )
        self.assertIn(b"no active subscribers to notify", news_response.data)

        product_response = self.client.post(
            "/admin/products/new",
            data={
                "name": "No subscriber product",
                "description": "Product details.",
                "published": "on",
                "notify_on_publish": "on",
            },
            follow_redirects=True,
        )
        self.assertIn(b"no active subscribers to notify", product_response.data)

        product_without_notification = self.client.post(
            "/admin/products/new",
            data={
                "name": "Notifications disabled product",
                "description": "Product details.",
                "published": "on",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Subscriber notifications are off", product_without_notification.data)

        with self.app.app_context():
            self.assertFalse(News.query.filter_by(title="No subscriber news").one().notification_sent)
            self.assertFalse(Product.query.filter_by(name="No subscriber product").one().notification_sent)
