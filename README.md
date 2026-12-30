# Willie Avendano — Class Resource Site

**Live site: [class.avendano.xyz](https://class.avendano.xyz)**

A digital hub for students in my high school Math and Science courses. This site provides easy access to course materials, assignments, and supplementary resources to support learning inside and outside the classroom.

## What You'll Find Here

- Course notes and handouts
- Assignment details and due dates
- Study guides and review materials
- Links to helpful tools and external resources

## Courses

This site supports multiple high school Math and Science courses. Check the relevant section for your class.

## For Students

Bookmark this page and check back regularly for updates. If you have trouble accessing any materials, reach out directly.

## For Maintainers

- Static HTML with no build step. Vercel deploys `master` to class.avendano.xyz; other branches get preview deployments.
- `.vercelignore` lists the repo files that are not served (planning docs, tests, build scripts, video sources).
- `diag.html` is live: course pages link to it when their content fails to load.
- `tools/` holds generators, plus the sub-plan intake form. Student tools are in `computer-science-math/tools/`.
- Run the tests with `node --test tests/*.test.cjs`.

---

Site maintained by Willie Avendano.
