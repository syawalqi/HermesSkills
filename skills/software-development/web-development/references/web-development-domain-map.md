# Web Development — Complete Domain Map

41 chapters across 7 parts. Covers every angle: foundations → frontend → backend → databases → security → deployment/devops → advanced/professional.

## Part 1: Foundations (Ch01–03)

| # | Topic | Focus |
|---|-------|-------|
| 01 | How the Web Works | HTTP/HTTPS, DNS, URLs, Client-Server Model, Request-Response Cycle, Status Codes, Headers |
| 02 | Internet & Networking Fundamentals | TCP/IP Stack, Ports, Protocols, Packets, IP Addressing, OSI Model, Latency & Bandwidth |
| 03 | The Browser Engine | Rendering Engine, DOM/CSSOM Construction, Critical Rendering Path, DevTools, V8/JavaScript Engine, Reflow & Repaint |

## Part 2: Frontend (Ch04–10)

| # | Topic | Focus |
|---|-------|-------|
| 04 | HTML5 & Semantic Markup | Semantic Tags, Forms & Validation, ARIA Accessibility, SEO Meta Tags, Head Elements, Microdata |
| 05 | CSS Core | Selectors & Specificity, Box Model, Flexbox, CSS Grid, Responsive Design, Media Queries, Custom Properties, Positioning |
| 06 | CSS Preprocessors & Frameworks | SASS/SCSS, Tailwind CSS, BEM Methodology, PostCSS, CSS-in-JS Solutions, Utility-First vs Component CSS |
| 07 | JavaScript Core | Data Types, Scope & Closures, Hoisting, Prototype Chain, `this` Keyword, Event Loop, Promises, async/await, Modules |
| 08 | DOM Manipulation & Browser APIs | DOM Traversal & Manipulation, Event Bubbling/Capturing, Fetch API, AJAX, Web Storage, Canvas, Geolocation, Web Workers |
| 09 | TypeScript | Static Types, Interfaces, Type Aliases, Generics, Enums, Utility Types, tsconfig, Strict Mode, Declaration Files |
| 10 | Frontend Frameworks | React vs Vue vs Svelte, Component Model, Reactivity, Virtual DOM, JSX, SFC, When to Use What |

## Part 3: Backend (Ch11–16)

| # | Topic | Focus |
|---|-------|-------|
| 11 | Server-Side Languages | Node.js (Express), Python (FastAPI/Django), PHP (Laravel), Go (Fiber) — Comparative Analysis, Runtime Characteristics |
| 12 | RESTful API Design | Resources, CRUD Mapping, HTTP Status Codes, Versioning, OpenAPI/Swagger, HATEOAS, Pagination, Filtering, Sorting |
| 13 | GraphQL | Schema Definition, Queries, Mutations, Subscriptions, Apollo Client/Server, N+1 Problem, DataLoader, Federation |
| 14 | Authentication & Authorization | Session-Based Auth, JWT, OAuth2 Flow, Passkeys, RBAC, SAML SSO, Social Login, Passwordless Auth |
| 15 | Caching Strategies | Browser Cache, CDN (Cloudflare), Redis, Memcached, Cache Invalidation, ETags, Cache-Control Headers, Application-Level Caching |
| 16 | File Uploads & Processing | Multer/Formidable, S3/Cloud Storage, Base64, Image Optimization (Sharp), Video Transcoding, CSV/Excel Parsing, Streaming |

## Part 4: Databases (Ch17–20)

| # | Topic | Focus |
|---|-------|-------|
| 17 | SQL Databases | PostgreSQL vs MySQL, Schema Design, Normalization, Indexes, ACID Properties, Transactions, Joins, Query Optimization, EXPLAIN |
| 18 | NoSQL Databases | MongoDB (Document), Redis (Key-Value), Neo4j (Graph) — Use Cases, Trade-offs, CAP Theorem, Data Modeling |
| 19 | ORMs & Query Builders | Prisma, Drizzle, Eloquent, TypeORM, Mongoose, Sequelize — Migrations, Relationships, Performance, N+1 Prevention |
| 20 | Database Design Patterns | Migrations, Seeders, Relationships (1:1, 1:N, M:N), Polymorphic, Soft Deletes, EAV, Multi-Tenancy, Audit Trails |

## Part 5: Security (Ch21–24)

| # | Topic | Focus |
|---|-------|-------|
| 21 | Web Security (OWASP Top 10) | XSS, CSRF, SQL Injection, SSRF, RCE, IDOR, Security Headers (CSP, HSTS, X-Frame-Options), Input Validation |
| 22 | HTTPS & TLS | Certificate Types, Let's Encrypt (Certbot), HSTS, mTLS, TLS 1.3, Cipher Suites, Certificate Pinning, OCSP Stapling |
| 23 | Authentication Security | Bcrypt/Argon2 Hashing, Rate Limiting, MFA/2FA, Brute Force Protection, Session Fixation, Secure Cookie Flags, Account Lockout |
| 24 | API Security | Rate Limiting (Token Bucket), Input Validation/Sanitization, CORS Configuration, API Keys, Webhook HMAC, JWT Attacks, OWASP API Top 10 |

## Part 6: Deployment & DevOps (Ch25–32)

| # | Topic | Focus |
|---|-------|-------|
| 25 | Version Control with Git | Branching Strategies (Git Flow, GitHub Flow, Trunk-Based), Merge vs Rebase, Conventional Commits, Hooks, Submodules |
| 26 | CI/CD Pipelines | GitHub Actions, GitLab CI, Build Stages, Test Stages, Deployment Stages, Rollback Strategies, Secrets Management, Artifacts |
| 27 | Containerization (Docker) | Dockerfiles Best Practices, Multi-Stage Builds, Docker Compose, Networking, Volumes, Health Checks, Security Scanning |
| 28 | Cloud Platforms & Hosting | AWS (EC2, S3, CloudFront, RDS), Vercel, Netlify, DigitalOcean, Railway — Platform Comparison, Cost Optimization |
| 29 | Linux Server Administration | VPS Setup, SSH Hardening (Key Auth, Fail2Ban), Firewalls (UFW/iptables/nftables), User Management, Cron, Log Rotation |
| 30 | Web Servers & Reverse Proxies | Nginx Configuration, Apache, Caddy — Virtual Hosts, SSL Termination, gzip, Rate Limiting, Load Balancing, Caching |
| 31 | Domain, DNS & CDN | Registrars, A/CNAME/AAAA/MX Records, Cloudflare, DNSSEC, Subdomain Management, Email Records (SPF, DKIM, DMARC) |
| 32 | Process Management & Monitoring | PM2, Supervisor, systemd Services, Uptime Monitoring, Self-Healing, Resource Limits, Alerting (PagerDuty, Slack) |

## Part 7: Advanced & Professional (Ch33–41)

| # | Topic | Focus |
|---|-------|-------|
| 33 | Performance Optimization | Core Web Vitals, LCP/FID/CLS, Lazy Loading, Code Splitting, Lighthouse Audits, Critical CSS, Font Optimization |
| 34 | Testing Strategies | Unit Testing (Vitest/Jest), Integration Testing, E2E (Playwright/Cypress), TDD, Mocking, Test Coverage, Visual Regression |
| 35 | Real-Time Communication | WebSockets, Socket.io, Server-Sent Events, WebRTC, Long Polling, Use Case Comparison, Scaling Real-Time Connections |
| 36 | Code Quality & Architecture | ESLint/Prettier, Clean Architecture, SOLID Principles, Monorepos (Turborepo/Nx), Dependency Injection, Design Patterns |
| 37 | Search Engine Optimization | Meta Tags, JSON-LD Structured Data, Sitemaps, robots.txt, Google Analytics/Search Console, Core Web Vitals Impact on SEO |
| 38 | Progressive Web Apps (PWAs) | Service Workers, Cache API, Web App Manifest, Push Notifications, IndexedDB, Offline Strategies, App Shell Model |
| 39 | Internationalization (i18n) | Locale, Translation Libraries (i18next), RTL Support, Number/Date Formatting (Intl API), Pluralization, Content Localization |
| 40 | Logging, Monitoring & Observability | Structured Logging (Winston/Pino), Error Tracking (Sentry), OpenTelemetry, Metrics (Prometheus/Grafana), Distributed Tracing |
| 41 | Microservices & Scalable Architecture | Message Queues (RabbitMQ, Kafka), API Gateway, Service Discovery, Event-Driven Architecture, CQRS, Saga Pattern |
