import com.github.unidbg.AndroidEmulator;
import com.github.unidbg.linux.android.AndroidEmulatorBuilder;
import com.github.unidbg.linux.android.AndroidResolver;
import com.github.unidbg.linux.android.dvm.*;
import com.github.unidbg.linux.android.dvm.array.ByteArray;
import com.github.unidbg.arm.backend.Unicorn2Factory;

import java.io.File;
import java.util.HexFormat;

public class NativeDecoder {

    public static void main(String[] args) throws Exception {

        AndroidEmulator emulator =
            AndroidEmulatorBuilder.for64Bit()
                .setProcessName("com.yj.led")
                .addBackendFactory(new Unicorn2Factory(true))
                .build();

        try {

            emulator.getMemory().setLibraryResolver(
                new AndroidResolver(23)
            );

            VM vm = emulator.createDalvikVM(
                new File(
                    System.getProperty("user.home"),
                    "Downloads/LED+space_1.3.6.29_APKPure.apk"
                )
            );

            vm.setJni(new AbstractJni() {});
            vm.setVerbose(false);

            DalvikModule dm = vm.loadLibrary(
                new File("libys_parse_tlv.so"),
                false
            );

            dm.callJNI_OnLoad(emulator);

            DvmClass cmdUtils = vm.resolveClass(
                "com/yj/led/utils/CmdUtils"
            );

            DvmObject<?> instance = cmdUtils.newObject(null);

            String[][] tests = {

                {
                    "Packet 1 - Status 00",
                    "aa 55 ff ff 07 00 04 00 81 82 00 0b 04"
                },

                {
                    "Packet 2 - Status 09",
                    "aa 55 ff ff 07 00 05 00 81 82 09 15 04"
                },

                {
                    "Screen configuration",
                    "aa 55 ff ff 24 00 02 00 81 83 1b 1c "
                    + "00 60 00 80 00 07 00 03 08 25 00 00 "
                    + "01 00 ff 01 00 01 02 03 04 05 06 07 "
                    + "08 09 0a 0b b8 06"
                }
            };

            for (String[] test : tests) {

                System.out.println("\n--------------------");
                System.out.println(test[0]);

                byte[] data = HexFormat.of().parseHex(
                    test[1].replace(" ", "")
                );

                try {

                    DvmObject<?> result =
                        instance.callJniMethodObject(
                            emulator,
                            "parseBin([BI)Ljava/lang/String;",
                            new ByteArray(vm, data),
                            data.length
                        );

                    System.out.println(
                        "Decoded: " +
                        (result == null
                            ? "null"
                            : result.getValue())
                    );

                } catch (Exception e) {

                    e.printStackTrace();

                }
            }

        } finally {

            emulator.close();

        }
    }
}