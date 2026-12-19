"""Create the two independent native audio buses and their persistent user mix."""
import unreal as u

folder = '/Game/Prison/Audio/Settings'
tools = u.AssetToolsHelpers.get_asset_tools()
for name, cls, factory in (
    ('SC_Music', u.SoundClass, u.SoundClassFactory),
    ('SC_Effects', u.SoundClass, u.SoundClassFactory),
    ('SM_UserAudio', u.SoundMix, u.SoundMixFactory),
):
    asset = u.load_asset(folder + '/' + name) if u.EditorAssetLibrary.does_asset_exist(folder + '/' + name) else tools.create_asset(name, folder, cls, factory())
    assert asset
    if isinstance(asset, u.SoundClass):
        assert not asset.get_editor_property('parent_class'), 'Audio categories must be independent.'
    else:
        asset.set_editor_property('duration', -1.)
        asset.set_editor_property('fade_in_time', .08)
        asset.set_editor_property('fade_out_time', .08)
    assert u.EditorAssetLibrary.save_loaded_asset(asset)
u.log('GLIST_AUDIO_SETTINGS_ASSETS_READY')
