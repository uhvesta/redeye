interface I1 { default void m() { } }
interface I2 { default void m() { } }

enum EnumDefaultConflict implements I1, I2 {
    A
}
