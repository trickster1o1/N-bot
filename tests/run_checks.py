from tests import test_nlu, test_parser


def main() -> None:
    test_parser.test_open_app()
    test_parser.test_type_keeps_original_text()
    test_parser.test_shutdown_needs_confirm()
    test_parser.test_volume_percent()
    test_parser.test_switch_window()
    test_parser.test_hotkey_copy()
    test_parser.test_unknown()
    test_parser.test_run_command_needs_confirm()
    test_nlu.test_natural_open()
    test_nlu.test_natural_volume()
    test_nlu.test_natural_search()
    test_nlu.test_chat_greeting()
    test_nlu.test_natural_time()
    test_nlu.test_exact_command_still_works()
    print("all tests passed")


if __name__ == "__main__":
    main()
