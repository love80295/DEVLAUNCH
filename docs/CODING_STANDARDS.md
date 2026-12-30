# DevLaunch coding standards

Before each new feature read [AGENTS.md](../AGENTS.md), this file, the [personal learning guide](../PERSONAL_DOCUMENTATION.md), [development progress](DEVELOPMENT_PROGRESS.md), relevant architecture documents and the existing code. Surface conflicts before implementation and preserve product requirements. The owner should be able to explain, debug and maintain every important part.

## Structure and readability

- Use basic Python, descriptive names, explicit if/else branches, loops, small functions and simple classes. Prefer standard Django and DRF behavior. Avoid dense comprehensions, clever one-liners, unnecessary decorators, metaprogramming, advanced inheritance and extra layers. Preserve correctness, security and database integrity.
- Keep each app beside `manage.py`. Use `__init__.py`, `apps.py`, `models.py`, `admin.py`, `serializers.py`, `views.py`, `urls.py`, `tests.py` and `migrations/` as needed. Add files such as `permissions.py` or `tasks.py` only for actual functionality.
- Before introducing unfamiliar or advanced concepts or patterns, explain their purpose and why simpler alternatives are insufficient. Obtain owner approval first. Custom managers, repository or selector layers and service classes require both a genuine need and approval. Business logic in signals requires explicit approval.
- Write beginner-friendly English comments explaining what important code does and why. Cover non-obvious imports, model and serializer fields, relationships, validators, important conditions, business logic, authentication, permissions, querysets, API methods, error handling and unfamiliar Python or framework features. Keep comments current and avoid repeating obvious syntax.

## REST views and routing

Choose a concrete DRF generic view for standard CRUD. Avoid function-based views and low-level `APIView` when the standard views fit. Explain special-purpose exceptions before introducing them. Preserve working endpoints such as the health check.

| Required operations | Preferred view |
|---|---|
| Create, list or retrieve | `CreateAPIView`, `ListAPIView`, `RetrieveAPIView` respectively |
| Update or delete | `UpdateAPIView`, `DestroyAPIView` |
| List and create | `ListCreateAPIView` |
| Retrieve and update or delete | `RetrieveUpdateAPIView`, `RetrieveDestroyAPIView` |
| Retrieve, update and delete | `RetrieveUpdateDestroyAPIView` |
| Multiple standard resource operations across collection and detail routes | `ModelViewSet` registered with `DefaultRouter` |

Expose only required actions. Restrict HTTP methods, permissions and visible objects. Set `queryset`, `serializer_class`, `permission_classes`, `authentication_classes` and `lookup_field` where appropriate. Override `get_queryset()`, `perform_create()`, `perform_update()` or `get_serializer_class()` only when needed. Views coordinate requests, permission checks, querysets and responses. Use authentication and permission classes for access control and scope queries to the owner. Use `CreateAPIView` for registration when Module 2 Step 2 is approved.

## Serializers and validation

Use explicit fields in `serializers.ModelSerializer` or `serializers.Serializer`. Keep input normalization, serialization, deserialization, field checks in `validate_fieldname()` and checks involving multiple fields in `validate()` in the serializer. Use `create()` and `update()` for validated writes when appropriate. Use `read_only_fields` for server-owned output and `write_only=True` for secrets. Keep privileged attributes out of public input. Avoid duplicating validation in views. Preserve database constraints for concurrent requests and direct writes.

## Models and relationships

Use simple `models.Model` definitions, ordinary fields, simple lists of choice tuples and standard ORM queries. Prefer default IDs and table names unless the design requires a specific identifier. Add models and relationships only for clear requirements. Retain necessary relationships. Use database constraints where integrity depends on them.

For every `ForeignKey`, `OneToOneField` or `ManyToManyField`, document both models, why the link is necessary, cardinality and why that type fits, deletion behavior (`on_delete` where applicable), reverse access (`related_name` if used), PostgreSQL storage and a simple ORM query. A foreign key stores a referenced ID. A one-to-one link adds uniqueness. A many-to-many link uses a join table. See the [UserProfile example](architecture/DATABASE_DESIGN.md#22-users_userprofile-userprofile).

## Accounts and admin

- Import `User` from `django.contrib.auth.models`. Use the built-in manager, authentication backend and User admin. Do not implement authentication with `AbstractUser` or `AbstractBaseUser`. Store product roles, plans and verification in `UserProfile`. Keep staff and superuser permissions separate. Never infer verification from privileges.
- Follow the [identity and Simple JWT decisions](architecture/API_CONTRACT.md#identity-decisions-before-registration). Trim, normalize with `User.normalize_username()`, lowercase the full address and validate compatibility with both fields. Save exactly the same value in username and email. Create User and UserProfile together in `transaction.atomic()`. Handle only the unique username conflict after rollback. Preserve other integrity errors.
- Use Django password validators and `create_user()` or `set_password()`. Never persist, return or log raw passwords. Use `authenticate()` for future login and `check_password()` for direct password checks.
- Prefer `admin.site.register()` or `@admin.register()` with `list_display`, `search_fields` and `list_filter`. Avoid custom admin forms and complicated configuration without a genuine requirement.

## Verification

Stay within the approved step and respect the approval boundaries in AGENTS.md. Run Django checks and relevant tests in isolation. Never expose secrets, reset the database or modify development data to make a test pass. Report completed and skipped verification, including database tests. Update the [progress log](DEVELOPMENT_PROGRESS.md) with decisions, files, commands, actual results and pending work.

## Personal documentation

Every implementation step includes updating [PERSONAL_DOCUMENTATION.md](../PERSONAL_DOCUMENTATION.md) at the repository root before declaring completion. Keep it separate from progress and architecture documents. Maintain the introduction, technology stack, folder map and linked table of contents. Append or update the corresponding lesson promptly. Preserve prior learning, correct stale explanations and identify historical evidence, fresh verification and unresolved issues clearly. Never include real passwords, tokens, database credentials or API keys.

Use simple English, Markdown headings, tables, short code examples and simple Mermaid diagrams where they help. Group lessons under `## Module N — Module Name` and `### Step N — Step Name`. Use all of the following numbered level-four headings in order. Explain briefly when an item does not apply.

| Heading | Required content |
|---|---|
| 1. Objective | What this step builds |
| 2. Why Is This Required? | The DevLaunch need |
| 3. Prerequisite Concepts | Relevant Python, Django, DRF, PostgreSQL and backend concepts |
| 4. Files Created or Modified | Each relevant file and its responsibility |
| 5. Implementation Explanation | Real snippets, important lines, methods, conditions and business rules |
| 6. Internal Working | End-to-end flow and useful diagrams |
| 7. Database Impact | Tables, fields, constraints, relationships, migrations and ORM operations |
| 8. API Details | Each route, method, view class or function, serializer, authentication, permissions, request body, success and error bodies and status codes |
| 9. Postman Testing | Exact steps, headers, authorization, body and expected responses |
| 10. Commands Executed | Important commands and their purpose |
| 11. Testing Results | Actual automated and manual observations, skipped checks and sources for historical results |
| 12. Security Considerations | Protections and why they matter |
| 13. Interview Revision Notes | Relevant questions with short answers |
| 14. Current Status and Next Step | Completed work, decisions, open issues and next scope awaiting approval |
