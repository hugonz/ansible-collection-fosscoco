# Contributing

Issues and pull requests are welcome.

- One change per pull request, with a changelog fragment in
  `changelogs/fragments/` (see
  [antsibull-changelog](https://github.com/ansible-community/antsibull-changelog/blob/main/docs/changelogs.md)),
  for example `changelogs/fragments/123-map-access.yml`:

  ```yaml
  minor_changes:
    - map - a new option ``...`` (https://github.com/hugonz/ansible-collection-fosscoco/pull/123).
  ```

- `ansible-test sanity` and `ansible-test units` must pass (CI runs them on
  every supported ansible-core).
- Modules keep check and diff modes, and need nothing beyond ansible-core.
- Behavior follows the installation's admin API: a module refuses what the
  installation would refuse, with the reason it gives.
