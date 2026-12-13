from __future__ import annotations

from LSP.plugin import command_handler
from LSP.plugin import LocationPicker
from LSP.plugin import LspPlugin
from LSP.plugin import OnPreStartContext
from LSP.plugin import Promise
from LSP.protocol import Location
from LSP.protocol import LSPAny
from lsp_utils import download_and_extract_github_asset
from lsp_utils import InstallDirectory
from lsp_utils import PlatformAssets
from lsp_utils import select_platform_asset
from typing_extensions import override
import sublime

MARKSMAN_TAG = '2026-02-08'
MARKSMAN_REPOSITORY = 'artempyanykh/marksman'
MARKSMAN_ASSETS: PlatformAssets = {
    'linux-arm64': 'marksman-linux-arm64',
    'linux-x64': 'marksman-linux-x64',
    'osx': 'marksman-macos',
    # There's no Windows ARM64 build. The x64 one runs emulated.
    'windows-arm64': 'marksman.exe',
    'windows-x64': 'marksman.exe',
}
MARKSMAN_BINARY = 'marksman.exe' if sublime.platform() == 'windows' else 'marksman'


class Marksman(LspPlugin):
    @classmethod
    @override
    def on_pre_start_async(cls, context: OnPreStartContext) -> None:
        asset = select_platform_asset(MARKSMAN_ASSETS)
        storage_path = cls.plugin_storage_path
        install_dir = InstallDirectory(
            storage_path,
            'server',
            MARKSMAN_TAG,
            asset,
            # unversioned directory used by previous releases
            legacy_dirs=[storage_path / 'bin'],
        )
        server_dir = install_dir.install(
            lambda path: download_and_extract_github_asset(
                MARKSMAN_REPOSITORY, MARKSMAN_TAG, asset, path, filename=MARKSMAN_BINARY,
                executables=[MARKSMAN_BINARY]
            )
        )
        # The version file of the unversioned installation used by previous releases.
        (storage_path / 'VERSION').unlink(missing_ok=True)
        context.variables['server_path'] = str(server_dir / MARKSMAN_BINARY)

    @command_handler('marksman.findReferences')
    def on_find_references(self, arguments: list[LSPAny] | None) -> Promise[None]:
        if arguments and isinstance(argument := arguments[0], dict) and 'locations' in argument:
            self._handle_show_references(argument['locations'])
        return Promise.resolve(None)

    def _handle_show_references(self, references: list[Location]) -> None:
        session = self.weaksession()
        if not session:
            return
        view = sublime.active_window().active_view()
        if not view:
            return
        if len(references) == 1:
            args = {
                'location': references[0],
                'session_name': session.config.name,
            }
            window = view.window()
            if window:
                window.run_command('lsp_open_location', args)
        elif references:
            LocationPicker(view, session, references, side_by_side=False)
        else:
            sublime.status_message('No references found')


def plugin_loaded() -> None:
    Marksman.register()


def plugin_unloaded() -> None:
    Marksman.unregister()
