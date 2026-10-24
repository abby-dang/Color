Project overview: This NTMS is designed to solve the operational overhead of running a nail salon. Owners need an easy way to manage staff, shop queues, service offerings, and pricing, while techs need a simple way to register and interact with the shop queue. The platform is being built around role-based access, so owners, techs, and other users will eventually see different functionality tailored to their needs. A planned core feature is a shared, PIN-accessible queue dashboard for nail techs, receptionists, and owners to view technician priority and skill-based service assignment in real time.

Architecture: `api/` handles HTTP, `middleware/` verifies JWT, `services` holds business logic, `db/` holds the Supabase client

Conventions:
- Raise exceptions in services; the API layer catches them and returns JsonResponse. 
- No database calls in the API layer
- Docstring format
- Access `response.data[0]` with bracket notation
- use camel_case for methods
- JsonResponse errors should start with 'Error:' 

Security rules: 
- never commit .env
- never put PINS or user IDs in URLs
- hash PINs with bcrypt

Preferences:
- explain concepts and review my code
- write method by method
