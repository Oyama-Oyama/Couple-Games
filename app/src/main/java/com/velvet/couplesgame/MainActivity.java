package com.velvet.couplesgame;

/**
 * Stable, always-enabled entry point.
 *
 * <p>This is a real activity rather than an {@code activity-alias} so its enabled state is
 * never touched by disguise switching. Old home-screen shortcuts, Android Studio run
 * configurations and explicit {@code am start -n .../.MainActivity} launches keep working
 * in every disguise state, and because it has no launcher intent filter it never adds an
 * extra home-screen icon.
 */
public class MainActivity extends GameActivity {
}
