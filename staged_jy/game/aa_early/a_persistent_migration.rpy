init -999 python:
    import renpy.store as store
    import renpy.exports as renpy
    import os
    import pickle
    import zlib

    def _migrate_persistent_data_v8():
        """
        Safely migrate Python 2 / Ren'Py 7 persistent files (from previous PC/Android ports)
        to Ren'Py 8 format while leaving native Ren'Py 8 persistent files untouched.
        """
        EXCLUDED_ATTRIBUTES = {
            '_version',
            '_renpy_version',
            '_save_game_slots',
            '_location',
            '_game_menu_screen',
            '_main_menu_screen',
            'windows',
            'macintosh',
            'linux',
            'android',
            'ios'
        }

        old_persistent_path = os.path.join(renpy.config.savedir, "persistent")
        migrated_marker_path = os.path.join(renpy.config.savedir, "persistent.migrated")

        if not os.path.exists(old_persistent_path) or os.path.exists(migrated_marker_path):
            return

        try:
            with open(old_persistent_path, 'rb') as f:
                raw_data = f.read()
            data = zlib.decompress(raw_data)
        except Exception as e:
            print("Error decompressing persistent file: %s" % e)
            return

        # First check if it is already a native Python 3 / Ren'Py 8 persistent file
        is_py3_native = False
        try:
            py3_obj = pickle.loads(data)
            rver = getattr(py3_obj, '_renpy_version', None)
            if isinstance(rver, (tuple, list)) and len(rver) > 0 and rver[0] >= 8:
                is_py3_native = True
            elif not isinstance(py3_obj, Exception):
                # Readable cleanly in Python 3 without latin1 fallback
                is_py3_native = True
        except Exception:
            is_py3_native = False

        if is_py3_native:
            # Native Ren'Py 8 persistent: Ren'Py will load it directly without conversion
            return

        print("Old Ren'Py 6/7 'persistent' file detected. Migrating to Ren'Py 8 format...")
        old_persistent = None
        try:
            old_persistent = pickle.loads(data, encoding='latin1')
        except Exception as e:
            print("Error loading old 'persistent' file: %s" % e)
            try:
                os.rename(old_persistent_path, old_persistent_path + ".corrupt")
            except OSError:
                pass
            return

        if old_persistent is None:
            return

        migrated_count = 0
        for attr in dir(old_persistent):
            if not attr.startswith('__') and not callable(getattr(old_persistent, attr)) and attr not in EXCLUDED_ATTRIBUTES:
                try:
                    value = getattr(old_persistent, attr)
                    setattr(store.persistent, attr, value)
                    migrated_count += 1
                except Exception:
                    pass

        if not getattr(store.persistent, 'language', None):
            store.persistent.language = "russian"

        print("Migration completed. %d attributes transferred." % migrated_count)
        try:
            renpy.save_persistent()
            os.rename(old_persistent_path, migrated_marker_path)
        except Exception as e:
            print("Failed saving migrated persistent: %s" % e)

    _migrate_persistent_data_v8()
