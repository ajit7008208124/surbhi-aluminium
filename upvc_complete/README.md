# Surbhi Aluminium | ERP + Customer Website (MVP)

## Run
```bash
python -m venv .venv
# activate virtual environment
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
- Customer website: http://127.0.0.1:8000/
- Protected dashboard: http://127.0.0.1:8000/dashboard/
- Admin CRUD: http://127.0.0.1:8000/admin/
- Public photo gallery: http://127.0.0.1:8000/gallery/

## Included
Public responsive product catalog, inquiry form, staff login, dashboard, Django Admin CRUD for products, customers, inquiries, quotes and orders. Quote total uses width(mm)*height(mm)/92903.04 * rate/sqft * quantity. Rate is captured on quote to avoid price changes affecting old quotes. Amount excludes GST, fitting, transportation and discounts.

## Website languages
Visitors can switch between English and Hindi in the customer website and gallery navigation. The choice is saved in browser storage when available and requires JavaScript. Built-in interface text is translated; product names and descriptions, uploaded photo details, and customer-entered messages remain in their original language. The ERP staff and Django admin interfaces remain in English.

## Enquiries and notifications
- Customers can submit project enquiries without a page reload; the form also works without JavaScript.
- Active staff users can open the dashboard or admin to see a count of unread enquiries. Click **Enquiries** in the top navigation to open the enquiry inbox at http://127.0.0.1:8000/dashboard/enquiries/. The count refreshes every 15 seconds while the page is open; the inbox prompts for a refresh when new enquiries arrive.
- The enquiry inbox shows all enquiries with search, status filters and pagination. Marking an enquiry as read updates its status for the whole staff team. Existing enquiries are initially considered unread after the migration.
- These are in-app notifications only; no email, SMS, push or background notifications are configured. Run database migrations after updating the application.

## Gallery photos
- In the admin panel, open **Photo gallery → Gallery photos → Add**, enter a title, choose a category and upload a JPEG, PNG or WebP image (maximum 8 MB). Tick **Is published** to show it to customers, then save. New photos are unpublished by default.
- Staff with the appropriate Django permissions can edit photos or publish/unpublish selected records. Customers can filter published photos by category on the gallery page.
- The gallery also includes clearly labelled Pexels stock photos as design examples; these are not presented as the business's own projects. They are separate from uploaded records and require an internet connection.
- Uploaded files are stored under the project's media directory. Unpublished photos are hidden from the gallery listing, but uploaded files are not private if someone knows their URL. Replacing or deleting a record does not automatically delete files; manage old media and backups separately.
- Django serves local uploads only in development when DEBUG is enabled. On Azure, without Blob credentials, uploads and management of uploaded gallery photos are disabled, and only the design-example photos are shown. Existing records and files are not deleted. To enable uploads later, configure Blob storage and short-lived signed URLs. Anyone holding a signed URL can use it until it expires, so unpublished uploads should not contain confidential material. Back up uploaded media separately from the database.

## Still needed for production
PDF quotations and invoices, GST tax configuration, payment tracking, stock ledger and materials/BOM, role-based permissions, customer-facing order tracking, reporting, broader automated tests, deployment/security hardening, backups and CSRF/rate-limit anti-spam. SQLite on App Service has significant reliability limitations; debug settings are for local development only. Bootstrap uses CDN. No sample sales data is fabricated.

## Azure deployment workflow
The workflow builds and tests the `upvc_complete` directory using Python 3.12, then deploys it to the `surbhi-aluminium` Production slot on pushes to `main` or when manually triggered. It authenticates to App Service with a publish profile rather than an Azure login action.

To configure deployment credentials:
1. In the Azure portal, open the **surbhi-aluminium** App Service. Enable SCM basic publishing authentication if permitted by your organization's security policy. Publish profiles use long-lived credentials; OIDC is the more secure alternative.
2. Set the App Service setting `WEBSITE_WEBDEPLOY_USE_SCM` to `true` **before** downloading the publish profile for this Linux app. On the app's Overview page, choose **Download publish profile** for the Production slot.
3. In the GitHub repository, open **Settings → Secrets and variables → Actions → New repository secret**. Name it `AZURE_WEBAPP_PUBLISH_PROFILE` and paste the complete downloaded profile into the value field. Do not commit the profile or share it in chat.
4. Commit and push the workflow change, then check the GitHub Actions run. Rotate the publish profile and update the secret if credentials are exposed or reset.

### Azure resources and settings
1. Use a **Linux** Python 3.12 App Service and enable HTTPS only. For the requested SQLite setup, run only one App Service instance, disable scale-out, and verify that `/home` is persistent and writable on your plan. Blob storage is optional; without it, uploaded gallery photos are unavailable and only design examples are shown.
2. In App Service **Environment variables**, configure these application settings (store secret values securely, for example as Key Vault references; do not commit them):

	| Setting | Value |
	| --- | --- |
	| `SCM_DO_BUILD_DURING_DEPLOYMENT` | `true` (Oryx installs dependencies and runs `collectstatic`) |
	| `DJANGO_DEBUG` | `0` |
	| `DJANGO_SECRET_KEY` | A new, long, unpredictable Django secret key, unique to this deployment |
	| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostname(s), without `https://`; if omitted, Azure's `WEBSITE_HOSTNAME` is used |
	| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated HTTPS origins, e.g. `https://surbhi-aluminium.azurewebsites.net`, plus any custom domain origins |
	| `DB_SQLITE_PATH` | `/home/data/db.sqlite3` (startup creates `/home/data` if needed; `/home` must be writable and persistent) |
	| `AZURE_STORAGE_CONNECTION_STRING` | Optional: HTTPS storage account connection string containing an account key for gallery uploads |
	| `AZURE_STORAGE_CONTAINER` | Required if a connection string is configured: name of the existing private media container |

	If `DB_SQLITE_PATH` is set on Azure, it takes precedence over PostgreSQL settings. It must be an absolute path under `/home`, outside `/home/site/wwwroot`. The startup script creates `/home/data` when the path is under that directory; for other paths or nested subdirectories, create the parent directory separately. Azure Blob URLs are signed for one hour; treat them as bearer links while valid. This setup uses account-key authentication, so protect and rotate the key. Uploaded images may be visible to anyone with a current signed URL, including draft-image URLs exposed to staff.
3. Under App Service **Configuration → General settings**, set the startup command to `bash startup.sh`. The script starts Gunicorn automatically when App Service starts or restarts. Oryx builds the deployment artifact with the application directory as its root. Set all application settings **before** deploying because Oryx invokes Django during the build.
4. Deploy via GitHub Actions. Using the App Service SSH console, run `python manage.py migrate --noinput` **once per release** before directing traffic to code that requires new schema, and run `python manage.py createsuperuser` for the first administrator. If SSH is unavailable and migrations are actually needed, take a verified database backup, restrict the app to one instance, set `RUN_DB_MIGRATIONS=1` temporarily, and restart using `bash startup.sh`. Check the application logs for successful migrations, then immediately remove the setting or set it to `0`; otherwise every restart reruns migrations and overlapping instances can race. This is not a concurrency lock, and even a single configured instance may overlap during platform restarts.

	For initial administrator creation without SSH, after database migrations have succeeded and the app is running, temporarily add these App Service environment settings together: `BOOTSTRAP_ADMIN=1`, `BOOTSTRAP_ADMIN_USERNAME=admin`, and `BOOTSTRAP_ADMIN_PASSWORD` set to a unique, strong password (at least 12 characters). The password `admin` is rejected as unsafe. Store the password directly in Azure or as a Key Vault reference; never commit or share it. The next startup creates the account only if no superuser exists, and never changes an existing account or password. Check the application logs for the success message, then immediately remove `BOOTSTRAP_ADMIN`, `BOOTSTRAP_ADMIN_USERNAME` and `BOOTSTRAP_ADMIN_PASSWORD` and restart. Setup errors prevent startup until corrected or the flag is removed. Use one instance and avoid overlapping starts; the existence check is not a distributed lock. If any superuser already exists or `admin` is already taken, no new account is created. This does not reset or recover an existing password.
5. Test the public site, staff login, admin styling and the example gallery. Test a gallery upload only if Blob storage is configured. Set up monitoring, regular backups and restore testing. Configure a separate media-serving domain if required by your security policy, and implement production rate limiting and other deployment hardening before going live. The app trusts App Service's `X-Forwarded-Proto` header in production; only expose it behind the trusted Azure proxy with HTTPS enforced.

**SQLite limitations:** `/home` is shared/network-backed storage on App Service and SQLite can experience locking, performance problems or corruption depending on filesystem locking and concurrency, even with one instance. A single instance reduces but does not eliminate these risks. Use this only for low-traffic evaluation, not critical customer or ERP data. Test locking and persistence on your actual plan, monitor errors, and maintain verified, consistent backups outside App Service. A managed database is recommended for production.

**Existing data:** The workflow excludes the local SQLite database and media directory; it does not migrate customer records, accounts, enquiry data or existing photos to Azure. A new Azure SQLite file starts empty. Before copying any existing database, take a consistent backup and plan a secure, controlled transfer with the application stopped; never overwrite a database containing data you need. Migrations and superuser creation do not transfer local data. `.gitignore` only prevents new untracked files from being added; it does not remove secrets or data already tracked by Git.
