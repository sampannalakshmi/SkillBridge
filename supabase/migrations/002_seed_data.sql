-- SkillBridge Seed Data for Supabase Catalogue Tables
-- Uses verified official documentation URLs and clearly labelled sample MVP opportunities.

INSERT INTO public.skills (name, category, description) VALUES
  ('Python', 'Programming', 'General-purpose programming language widely used in backend, data, and AI.'),
  ('JavaScript', 'Programming', 'Core language of the web for interactive frontend and Node.js applications.'),
  ('TypeScript', 'Programming', 'Statically typed superset of JavaScript for scalable web apps.'),
  ('Java', 'Programming', 'Object-oriented language used in enterprise backends and Android.'),
  ('C++', 'Programming', 'Systems and competitive programming language with manual memory control.'),
  ('HTML & CSS', 'Frontend', 'Semantic web markup and modern responsive styling.'),
  ('React', 'Frontend', 'Component-based UI library for building modern web interfaces.'),
  ('Tailwind CSS', 'Frontend', 'Utility-first CSS framework for rapid UI development.'),
  ('FastAPI', 'Backend', 'Modern, high-performance Python web framework for building REST APIs.'),
  ('Node.js', 'Backend', 'JavaScript runtime for building server-side applications and APIs.'),
  ('REST APIs', 'Backend', 'Architectural style for stateless HTTP web services and JSON endpoints.'),
  ('SQL', 'Databases', 'Structured Query Language for relational database querying and schema design.'),
  ('PostgreSQL', 'Databases', 'Advanced open-source relational database with JSONB and strong ACID guarantees.'),
  ('Git & GitHub', 'Tools', 'Distributed version control and collaborative code hosting.'),
  ('Docker', 'Tools', 'Containerization platform for packaging applications and dependencies.'),
  ('Data Structures & Algorithms', 'Computer Science', 'Arrays, trees, graphs, hashing, sorting, and algorithmic complexity.'),
  ('Object-Oriented Programming', 'Computer Science', 'Classes, inheritance, polymorphism, encapsulation, and SOLID design.'),
  ('Operating Systems & Networking', 'Computer Science', 'Processes, threads, memory, HTTP, DNS, and TCP/IP fundamentals.'),
  ('Machine Learning', 'Computer Science', 'Supervised/unsupervised learning, feature engineering, and model evaluation.'),
  ('Problem Solving & Communication', 'Soft Skills', 'Structured debugging, technical writing, and team collaboration.')
ON CONFLICT (name) DO NOTHING;

INSERT INTO public.job_roles (title, description, experience_level, avg_learning_weeks) VALUES
  ('Python Developer', 'Build backend services, automation tools, data pipelines, and REST APIs using Python.', 'Entry-Level / Intern', 10),
  ('Frontend Developer', 'Design and build accessible, responsive user interfaces with React, JavaScript, and CSS.', 'Entry-Level / Intern', 10),
  ('Backend Developer', 'Architect scalable APIs, relational database schemas, authentication, and server logic.', 'Entry-Level / Intern', 12),
  ('Full Stack Developer', 'Develop end-to-end web applications spanning React frontends, APIs, and PostgreSQL databases.', 'Entry-Level / Intern', 14),
  ('AI Engineer', 'Integrate LLMs, prompt engineering, structured outputs, and intelligent backend workflows.', 'Entry-Level / Intern', 14),
  ('Data Analyst', 'Clean, query, and visualize datasets using SQL, Python, and analytical dashboards.', 'Entry-Level / Intern', 10),
  ('Machine Learning Engineer', 'Train, evaluate, and deploy predictive machine learning models in production pipelines.', 'Entry-Level / Intern', 16),
  ('Software Developer', 'Solve algorithmic problems and build reliable software across core CS fundamentals.', 'Entry-Level / Intern', 12)
ON CONFLICT (title) DO NOTHING;
