import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests import set_up_home
from skill_pilot import agent_discovery, agents, cleanup, operations, profiles, projects, store
from skill_pilot.scan import scan, suggestions
from skill_pilot.sync import visibility


DOUBAO_WORKSPACE = 'Library/Application Support/Doubao/Default/.doubao/agent_mode/workspace'
LEGACY_DOUBAO_WORKSPACE = 'Library/Application Support/DoubaoWork/Default/.doubaowork/agent_mode/workspace'


class AgentDetectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='skill pilot new user ')
        self.addCleanup(self.temp.cleanup)
        set_up_home(self, Path(self.temp.name) / 'New User Home')
        self.home.mkdir()

    def install_app(self, profile):
        app = self.home / 'Applications' / profile['detect']['apps'][0]
        app.mkdir(parents=True)
        return app

    def skill(self, relative, name):
        path = self.home / relative / name
        path.mkdir(parents=True, exist_ok=True)
        (path / 'SKILL.md').write_text(f'---\nname: {name}\ndescription: 示例\n---\n正文\n')
        return path

    def test_empty_home_ignores_the_developers_apps_and_commands(self):
        with patch.object(Path, 'home', return_value=self.home), patch.object(profiles.shutil, 'which') as which:
            inventory = scan(self.home)
            self.assertEqual(inventory['agents'], [])
            self.assertEqual(suggestions(self.home, inventory), [])
            which.assert_not_called()
        self.assertEqual(list(self.home.iterdir()), [])

    def test_apps_are_suggested_before_any_skill_directory_exists(self):
        for profile in profiles.ADDITIONAL_PROFILES:
            with self.subTest(agent=profile['id']):
                app = self.install_app(profile)
                before = store.physical_state(self.home)
                inventory = scan(self.home)
                row = next(a for a in inventory['agents'] if a['id'] == profile['id'])
                self.assertEqual(row['status'], 'profile_available')
                self.assertIn(str(app), row['evidence'])
                self.assertEqual(row['visible_skill_count'], 0)
                suggested = suggestions(self.home, inventory)
                self.assertEqual([p['id'] for p in suggested], [profile['id']])
                self.assertEqual(suggested[0]['skill_count'], 0)
                self.assertEqual(suggested[0]['skill_roots'], profile['skill_roots'])
                self.assertEqual(store.physical_state(self.home), before)
                app.rmdir()

    def test_configuration_directories_work_without_an_application_in_the_default_location(self):
        for profile in profiles.ADDITIONAL_PROFILES:
            for relative in profile['detect']['config_dirs']:
                with self.subTest(agent=profile['id'], config=relative):
                    home = self.home / profile['id'] / Path(relative).name
                    (home / relative).mkdir(parents=True)
                    result = agents.overview(home)
                    self.assertEqual([p['id'] for p in result['suggested']], [profile['id']])
                    self.assertEqual(result['suggested'][0]['skill_count'], 0)
                    self.assertFalse((home / '.skill-pilot').exists())

    def test_explicit_application_location_is_respected(self):
        applications = Path(self.temp.name) / 'Another Applications Folder'
        (applications / 'Cursor.app').mkdir(parents=True)
        inventory = scan(self.home, [applications])
        self.assertEqual([a['id'] for a in inventory['agents']], ['cursor'])
        self.assertEqual(scan(self.home, [])['agents'], [])

    def test_bare_doubao_data_does_not_identify_the_agent_or_override_legacy(self):
        data = self.home / 'Library/Application Support/Doubao'
        data.mkdir(parents=True)
        (data / 'Preferences').touch()
        self.assertEqual(agent_discovery.find(self.home)['candidates'], [])
        self.assertEqual(scan(self.home)['agents'], [])

        for name in ('DoubaoWork.app', '豆包工作.app'):
            with self.subTest(app=name):
                app = self.home / 'Applications' / name
                app.mkdir(parents=True, exist_ok=True)
                row, = scan(self.home)['agents']
                old_user = LEGACY_DOUBAO_WORKSPACE + '/.user_skills'
                self.assertEqual(row['evidence'], [str(app)])
                self.assertEqual(row['skill_roots'], [str(self.home / old_user)])
                self.assertEqual(profiles.by_id(self.home)['doubaowork']['link_root'], old_user)
                app.rmdir()

    def test_doubao_work_layout_can_be_detected_without_the_application_bundle(self):
        work_mode = (self.home / DOUBAO_WORKSPACE).parent
        work_mode.mkdir(parents=True)
        row, = scan(self.home)['agents']
        self.assertEqual(row['evidence'], [str(work_mode)])
        self.assertEqual(row['link_root'], DOUBAO_WORKSPACE + '/.user_skills')

    def test_doubao_bundle_routes_initial_setup_to_new_layout(self):
        app = self.home / 'Applications/Doubao.app'
        app.mkdir(parents=True)
        user = DOUBAO_WORKSPACE + '/.user_skills'
        inventory = scan(self.home)
        row, = inventory['agents']
        self.assertEqual(row['evidence'], [str(app)])
        self.assertEqual(row['visible_skill_count'], 0)
        self.assertEqual(suggestions(self.home, inventory)[0]['skill_roots'], [user])
        self.assertEqual(agent_discovery.find(self.home)['candidates'][0]['skill_roots'], [user])

        plan = store.preview(self.home, ['doubaowork'])
        store.apply(plan['plan_id'], self.home, ['doubaowork'])
        operations.bootstrap(self.home)
        self.assertTrue((self.home / user / 'skill-pilot').is_symlink())
        self.assertFalse((self.home / LEGACY_DOUBAO_WORKSPACE).exists())

    def test_coexisting_doubao_layouts_read_both_and_prefer_new_assignments(self):
        for name in ('Doubao.app', 'DoubaoWork.app'):
            (self.home / 'Applications' / name).mkdir(parents=True)
        user_roots = [base + '/.user_skills' for base in (DOUBAO_WORKSPACE, LEGACY_DOUBAO_WORKSPACE)]
        readonly_roots = [base + '/.skills' for base in (DOUBAO_WORKSPACE, LEGACY_DOUBAO_WORKSPACE)]
        for root, name in zip(user_roots, ('new-user', 'old-user')):
            self.skill(root, name)
        for root, name in zip(readonly_roots, ('new-builtin', 'old-builtin')):
            self.skill(root, name)

        inventory = scan(self.home)
        row, = inventory['agents']
        self.assertEqual(row['skill_roots'], [str(self.home / root) for root in user_roots])
        self.assertEqual(row['visible_names'], ['new-user', 'old-user'])
        categories = {r['path']: r['category'] for r in inventory['roots']}
        for root in readonly_roots:
            self.assertEqual(categories[str(self.home / root)], 'builtin')
            with self.assertRaisesRegex(ValueError, '自己管理'):
                agents._root(root, self.home)
        for root in user_roots + readonly_roots:
            with self.assertRaisesRegex(ValueError, '全局目录'):
                projects.validate_project_root(str(self.home / root), self.home)

        plan = store.preview(self.home, ['doubaowork'])
        store.apply(plan['plan_id'], self.home, ['doubaowork'])
        operations.bootstrap(self.home)
        self.assertEqual(visibility(self.home)['doubaowork']['available'], ['new-user', 'old-user', 'skill-pilot'])
        self.assertTrue((self.home / user_roots[0] / 'skill-pilot').is_symlink())
        self.assertTrue((self.home / user_roots[1] / 'old-user').is_symlink())
        self.assertFalse((self.home / user_roots[1] / 'skill-pilot').exists())

    def organize_legacy_doubao(self, home):
        (home / 'Applications/DoubaoWork.app').mkdir(parents=True)
        old = home / LEGACY_DOUBAO_WORKSPACE / '.user_skills/sample'
        old.mkdir(parents=True)
        (old / 'SKILL.md').write_text('---\nname: sample\ndescription: Sample\n---\n')
        ids = ['codex', 'doubaowork']
        store.apply(store.preview(home, ids)['plan_id'], home, ids)
        return old

    def test_upgrade_migrates_registered_links_with_or_without_legacy_data(self):
        for keep_data in (False, True):
            with self.subTest(keep_data=keep_data):
                home = self.home / str(keep_data)
                old = self.organize_legacy_doubao(home)
                (home / 'Applications/DoubaoWork.app').rmdir()
                if not keep_data:
                    shutil.rmtree(home / 'Library/Application Support/DoubaoWork')
                (home / 'Applications/Doubao.app').mkdir()
                operations.table(home)
                cleanup.preview(['sample'], home)
                operations.migrate_skill_layout(home)
                new = home / DOUBAO_WORKSPACE / '.user_skills/sample'
                self.assertTrue(new.is_symlink())
                self.assertEqual(new.resolve(), home / '.skill-pilot/store/sample')
                self.assertEqual(old.is_symlink(), keep_data)
                self.assertIsNone(operations.migrate_skill_layout(home))

    def test_coexisting_legacy_link_survives_other_assignments_and_undo(self):
        old = self.organize_legacy_doubao(self.home)
        (self.home / 'Applications/Doubao.app').mkdir()
        added = operations.apply_assign(
            [{'skill': 'sample', 'agent': 'codex', 'enabled': True}], home=self.home)
        new = self.home / DOUBAO_WORKSPACE / '.user_skills/sample'
        self.assertTrue(old.is_symlink())
        self.assertTrue(new.is_symlink())
        operations.undo(added['id'], home=self.home)
        self.assertTrue(old.is_symlink())
        operations.apply_assign(
            [{'skill': 'sample', 'agent': 'doubaowork', 'enabled': False}], home=self.home)
        self.assertFalse(old.is_symlink())
        self.assertFalse(new.is_symlink())

    def test_assign_before_dashboard_migration_keeps_the_legacy_grant(self):
        self.organize_legacy_doubao(self.home)
        (self.home / 'Applications/DoubaoWork.app').rmdir()
        shutil.rmtree(self.home / 'Library/Application Support/DoubaoWork')
        (self.home / 'Applications/Doubao.app').mkdir()

        operations.apply_assign(
            [{'skill': 'sample', 'agent': 'codex', 'enabled': True}], home=self.home)

        skill = operations.load(self.home)[1]['skills']['sample']
        self.assertEqual(skill['assigned_agents'], ['codex', 'doubaowork'])
        self.assertTrue((self.home / DOUBAO_WORKSPACE / '.user_skills/sample').is_symlink())

    def test_downgrade_with_a_registered_new_layout_still_loads(self):
        old = self.organize_legacy_doubao(self.home)
        new_app = self.home / 'Applications/Doubao.app'
        new_app.mkdir()
        operations.migrate_skill_layout(self.home)
        new_entry = DOUBAO_WORKSPACE + '/.user_skills/sample'
        self.assertIn(new_entry, operations.load(self.home)[1]['skills']['sample']['entries'])
        new_app.rmdir()
        shutil.rmtree(self.home / 'Library/Application Support/Doubao')

        operations.table(self.home)
        cleanup.preview(['sample'], self.home)
        self.assertTrue(old.is_symlink())
        self.assertEqual(visibility(self.home)['doubaowork']['available'], ['sample'])

    def test_reopening_after_undo_does_not_repeat_the_layout_migration(self):
        old = self.organize_legacy_doubao(self.home)
        (self.home / 'Applications/Doubao.app').mkdir()
        migrated = operations.migrate_skill_layout(self.home)
        new = self.home / DOUBAO_WORKSPACE / '.user_skills/sample'
        self.assertTrue(new.is_symlink())
        operations.undo(migrated['id'], home=self.home)
        history = operations.history(self.home)

        self.assertIsNone(operations.migrate_skill_layout(self.home))
        self.assertEqual(operations.history(self.home), history)
        self.assertTrue(old.is_symlink())
        self.assertFalse(new.is_symlink())

    def test_historical_restore_stops_before_touching_newly_protected_files(self):
        original = self.skill(DOUBAO_WORKSPACE + '/.skills', 'old-builtin')
        with patch.object(profiles, 'readonly_roots', return_value=set()):
            backup = store.backup(self.home, {'roots': [DOUBAO_WORKSPACE], 'plan_id': '', 'before': {}},
                                  lambda path: store.guard(path, self.home))
        added = self.skill(DOUBAO_WORKSPACE + '/.skills', 'new-builtin')
        with self.assertRaisesRegex(ValueError, '不安全的位置|只读目录'):
            store.restore(backup['backup_id'], self.home)
        self.assertTrue((original / 'SKILL.md').is_file())
        self.assertTrue((added / 'SKILL.md').is_file())

    def test_historical_custom_builtin_profile_retires_without_blocking_other_agents(self):
        root = DOUBAO_WORKSPACE + '/.skills'
        self.skill(root, 'builtin-sample')
        self.skill('.codex/skills', 'codex-sample')
        with patch.object(profiles, 'ADDITIONAL_PROFILES', []), \
                patch.object(profiles, '_NEW_DOUBAO_BUILTIN', 'unused-test-root'):
            store.apply(store.preview(self.home, ['codex'])['plan_id'], self.home, ['codex'])
            request = [{'id': 'historical-doubao', 'name': '旧自定义豆包', 'skill_root': root}]
            plan = agents.preview_join(request, self.home)
            agents.join(request, plan['plan_id'], home=self.home)
        before = store.physical_state(self.home / root)
        operations.table(self.home)
        _, registry, managed = operations.load(self.home)
        self.assertEqual(managed, ['codex'])
        self.assertEqual(registry['skills']['builtin-sample']['assigned_agents'], [])
        self.assertEqual(registry['skills']['builtin-sample']['entries'], [])
        self.assertEqual(visibility(self.home)['codex']['available'], ['codex-sample'])
        self.assertEqual(store.physical_state(self.home / root), before)

    def test_each_empty_agent_can_complete_first_setup_and_receive_a_skill(self):
        for profile in profiles.ADDITIONAL_PROFILES:
            with self.subTest(agent=profile['id']):
                home = self.home / profile['id']
                (home / 'Applications' / profile['detect']['apps'][0]).mkdir(parents=True)
                plan = store.preview(home, [profile['id']])
                self.assertEqual(plan['skills'], [])
                store.apply(plan['plan_id'], home, [profile['id']])
                self.assertEqual([p['id'] for p in profiles.managed(home)], [profile['id']])
                original = store.physical_state(home / profile['link_root'])
                installed = operations.bootstrap(home)
                entry = home / profile['link_root'] / 'skill-pilot'
                self.assertTrue(entry.is_symlink())
                self.assertEqual(entry.resolve(), home / '.skill-pilot/store/skill-pilot')
                self.assertEqual(visibility(home)[profile['id']]['available'], ['skill-pilot'])
                operations.undo(installed['id'], home=home)
                self.assertEqual(store.physical_state(home / profile['link_root']), original)

    def test_user_skills_are_separate_from_builtin_and_market_skills(self):
        for profile in profiles.ADDITIONAL_PROFILES:
            self.install_app(profile)
            self.skill(profile['link_root'], profile['id'] + '-user')
            self.skill(profile['readonly_roots'][0][0], profile['id'] + '-builtin')
        inventory = scan(self.home)
        for profile in profiles.ADDITIONAL_PROFILES:
            row = next(a for a in inventory['agents'] if a['id'] == profile['id'])
            self.assertEqual(row['visible_names'], [profile['id'] + '-user'])
            root = next(r for r in inventory['roots'] if r['path'] == str(self.home / profile['readonly_roots'][0][0]))
            self.assertNotEqual(root['category'], 'user')
            with self.assertRaisesRegex(ValueError, '自己管理'):
                agents._root(profile['readonly_roots'][0][0], self.home)
        self.assertEqual({p['id']: p['skill_count'] for p in suggestions(self.home, inventory)},
                         {p['id']: 1 for p in profiles.ADDITIONAL_PROFILES})

    def test_existing_custom_agent_profiles_keep_their_roots_and_behavior(self):
        custom = [profiles.custom('cursor', 'Cursor', '.cursor/skills'),
                  profiles.custom('workbuddy', 'WorkBuddy', '.workbuddy/skills')]
        path = self.home / '.skill-pilot/agents.json'
        path.parent.mkdir()
        path.write_text(json.dumps({'onboarded': ['cursor', 'workbuddy'], 'ignored': [], 'custom': custom}))
        before = path.read_bytes()
        catalog = profiles.all_profiles(self.home)
        for saved in custom:
            self.assertEqual(next(p for p in catalog if p['id'] == saved['id']), saved)
            self.assertEqual(sum(p['id'] == saved['id'] for p in catalog), 1)
        self.assertEqual(path.read_bytes(), before)

    def test_existing_users_can_join_empty_agents_assign_and_undo(self):
        self.skill('.codex/skills', 'sample')
        plan = store.preview(self.home)
        store.apply(plan['plan_id'], self.home)
        for profile in profiles.ADDITIONAL_PROFILES:
            self.install_app(profile)
        ids = [p['id'] for p in profiles.ADDITIONAL_PROFILES]
        plan = agents.preview_join(ids, self.home)
        self.assertEqual(plan['skills'], [])
        joined = agents.join(ids, plan['plan_id'], home=self.home)
        self.assertEqual(profiles.state(self.home).get('custom', []), [])
        before = {p['id']: store.physical_state(self.home / p['link_root']) for p in profiles.ADDITIONAL_PROFILES}
        assigned = operations.apply_assign([{'skill': 'sample', 'agent': a, 'enabled': True} for a in ids], home=self.home)
        for profile in profiles.ADDITIONAL_PROFILES:
            self.assertEqual(visibility(self.home)[profile['id']]['available'], ['sample'])
            self.assertTrue((self.home / profile['link_root'] / 'sample').is_symlink())
        operations.undo(assigned['id'], home=self.home)
        for profile in profiles.ADDITIONAL_PROFILES:
            self.assertEqual(store.physical_state(self.home / profile['link_root']), before[profile['id']])
        operations.undo(joined['id'], home=self.home)
        self.assertEqual([p['id'] for p in agents.overview(self.home)['suggested']], ids)

    def test_cursor_shared_skills_require_joint_enrollment_but_allow_separate_assignment(self):
        self.install_app(profiles.ADDITIONAL_PROFILES[0])
        (self.home / '.dsh').mkdir()
        self.skill('.agents/skills', 'shared')
        with self.assertRaisesRegex(ValueError, '一起选择'):
            store.preview(self.home, ['cursor'])
        plan = store.preview(self.home)
        self.assertIn('cursor', plan['agents'])
        store.apply(plan['plan_id'], self.home)
        self.assertEqual(visibility(self.home)['cursor']['available'], ['shared'])
        before = store.physical_state(self.home / '.agents/skills')
        result = operations.apply_assign([{'skill': 'shared', 'agent': 'cursor', 'enabled': False}], home=self.home)
        visible = visibility(self.home)
        self.assertNotIn('shared', visible['cursor']['available'])
        self.assertIn('shared', visible['codex']['available'])
        self.assertIn('shared', visible['dsh']['available'])
        operations.undo(result['id'], home=self.home)
        self.assertEqual(store.physical_state(self.home / '.agents/skills'), before)
        self.assertIn('shared', visibility(self.home)['cursor']['available'])

    def test_ignoring_an_empty_installed_agent_remains_visible_and_can_be_undone(self):
        self.skill('.codex/skills', 'sample')
        plan = store.preview(self.home)
        store.apply(plan['plan_id'], self.home)
        self.install_app(profiles.ADDITIONAL_PROFILES[2])
        plan = agents.preview_ignore('workbuddy', self.home)
        result = agents.ignore('workbuddy', plan['plan_id'], home=self.home)
        view = agents.overview(self.home)
        self.assertEqual([p['id'] for p in view['ignored']], ['workbuddy'])
        self.assertEqual(view['ignored'][0]['skill_count'], 0)
        self.assertEqual(view['suggested'], [])
        operations.undo(result['id'], home=self.home)
        self.assertEqual([p['id'] for p in agents.overview(self.home)['suggested']], ['workbuddy'])
