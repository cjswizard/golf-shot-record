plugins { id("com.android.application") }

android {
    namespace = "io.github.cjswizard.golfchagok"
    compileSdk = 36
    defaultConfig {
        applicationId = "io.github.cjswizard.golfchagok"
        minSdk = 26
        targetSdk = 36
        versionCode = (System.getenv("VERSION_CODE") ?: "1").toInt()
        versionName = System.getenv("VERSION_NAME") ?: "1.0"
    }
    buildTypes {
        release { isMinifyEnabled = false }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies { implementation("androidx.core:core:1.13.1") }
