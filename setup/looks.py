# The windows of Bob's setup and of his uninstaller. Tag says in which states a part is there.
W, H = 940, 560
TEXT = "Segoe UI Variable Text, Segoe UI"


def top(ground, go, go_text, go_over, round_, link, focus, head, soft):
    return f'''<Grid xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
 Width="{W + 80}" Height="{H + 80}" TextOptions.TextFormattingMode="Ideal" TextElement.FontFamily="{TEXT}" TextElement.FontSize="14.5" TextElement.Foreground="White">
<Grid.Resources>
 <Style x:Key="Focus"><Setter Property="Control.Template"><Setter.Value><ControlTemplate><Rectangle Margin="-4" RadiusX="{round_ + 4}" RadiusY="{round_ + 4}" Stroke="{focus}" StrokeThickness="2"/></ControlTemplate></Setter.Value></Setter></Style>
 <Style TargetType="Button"><Setter Property="Cursor" Value="Hand"/><Setter Property="FocusVisualStyle" Value="{{StaticResource Focus}}"/><Setter Property="Background" Value="Transparent"/><Setter Property="Foreground" Value="{link}"/><Setter Property="FontSize" Value="13.5"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="Button"><Border Background="Transparent" Padding="0,3"><TextBlock x:Name="T" TextDecorations="Underline" Text="{{TemplateBinding Content}}"/></Border>
   <ControlTemplate.Triggers><Trigger Property="IsMouseOver" Value="True"><Setter TargetName="T" Property="Foreground" Value="White"/></Trigger><Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.4"/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter></Style>
 <Style x:Key="Go" TargetType="Button"><Setter Property="Cursor" Value="Hand"/><Setter Property="FocusVisualStyle" Value="{{StaticResource Focus}}"/><Setter Property="Background" Value="{go}"/><Setter Property="Foreground" Value="{go_text}"/><Setter Property="BorderBrush" Value="Transparent"/>
  <Setter Property="Height" Value="44"/><Setter Property="MinWidth" Value="168"/><Setter Property="Padding" Value="26,0"/><Setter Property="FontWeight" Value="SemiBold"/><Setter Property="FontSize" Value="15"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="Button"><Border x:Name="B" Background="{{TemplateBinding Background}}" BorderBrush="{{TemplateBinding BorderBrush}}" BorderThickness="1" CornerRadius="{round_}" Padding="{{TemplateBinding Padding}}"><ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/></Border>
   <ControlTemplate.Triggers><Trigger Property="IsMouseOver" Value="True"><Setter TargetName="B" Property="Background" Value="{go_over}"/></Trigger><Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.4"/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter></Style>
 <Style x:Key="Quiet" TargetType="Button" BasedOn="{{StaticResource Go}}"><Setter Property="Background" Value="Transparent"/><Setter Property="BorderBrush" Value="#80FFFFFF"/><Setter Property="Foreground" Value="White"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="Button"><Border x:Name="B" Background="{{TemplateBinding Background}}" BorderBrush="{{TemplateBinding BorderBrush}}" BorderThickness="1" CornerRadius="{round_}" Padding="{{TemplateBinding Padding}}"><ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/></Border>
   <ControlTemplate.Triggers><Trigger Property="IsMouseOver" Value="True"><Setter TargetName="B" Property="Background" Value="#22FFFFFF"/></Trigger><Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.4"/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter></Style>
 <Style x:Key="Cap" TargetType="Button"><Setter Property="Width" Value="46"/><Setter Property="Height" Value="34"/><Setter Property="Focusable" Value="False"/><Setter Property="Tag" Value="{{x:Null}}"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="Button"><Border x:Name="B" Background="Transparent"><ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/></Border>
   <ControlTemplate.Triggers><Trigger Property="IsMouseOver" Value="True"><Setter TargetName="B" Property="Background" Value="#28FFFFFF"/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter></Style>
 <Style TargetType="CheckBox"><Setter Property="Cursor" Value="Hand"/><Setter Property="Foreground" Value="White"/><Setter Property="FontSize" Value="13.5"/><Setter Property="FocusVisualStyle" Value="{{StaticResource Focus}}"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="CheckBox"><StackPanel Orientation="Horizontal" Background="Transparent">
   <Border x:Name="B" Width="16" Height="16" CornerRadius="3" BorderThickness="1.3" BorderBrush="#D0FFFFFF"><Path x:Name="M" Visibility="Collapsed" Data="M2.4,6.6 L5.4,9.6 L10.8,3.6" Stroke="White" StrokeThickness="1.7" StrokeStartLineCap="Round" StrokeEndLineCap="Round"/></Border>
   <ContentPresenter Margin="11,0,0,0" VerticalAlignment="Center"/></StackPanel>
   <ControlTemplate.Triggers><Trigger Property="IsChecked" Value="True"><Setter TargetName="M" Property="Visibility" Value="Visible"/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter></Style>
 <Style x:Key="H" TargetType="TextBlock">{head}</Style>
 <Style x:Key="P" TargetType="TextBlock"><Setter Property="TextWrapping" Value="Wrap"/><Setter Property="LineHeight" Value="22"/><Setter Property="FontSize" Value="14.5"/><Setter Property="Foreground" Value="{soft}"/></Style>
</Grid.Resources>
<Border Margin="40" CornerRadius="12" Background="{ground}"><Border.Effect><DropShadowEffect BlurRadius="40" ShadowDepth="12" Direction="270" Opacity="0.45" Color="#0A0716"/></Border.Effect></Border>
<Canvas Width="{W}" Height="{H}"><Canvas.Clip><RectangleGeometry Rect="0,0,{W},{H}" RadiusX="12" RadiusY="12"/></Canvas.Clip><Rectangle Width="{W}" Height="{H}" Fill="{ground}"/>
'''


END = f'''
<StackPanel Canvas.Left="{W - 92}" Orientation="Horizontal"><Button x:Name="Min" Style="{{StaticResource Cap}}" AutomationProperties.Name="Minimise"><Path Data="M0,0 H10" Stroke="White" StrokeThickness="1"/></Button>
<Button x:Name="X" Style="{{StaticResource Cap}}" AutomationProperties.Name="Close"><Path Data="M0,0 L10,10 M10,0 L0,10" Stroke="White" StrokeThickness="1"/></Button></StackPanel>
</Canvas></Grid>'''

FOLDER = '''<StackPanel Orientation="Horizontal" Margin="0,0,0,9"><Path Data="M0.7,3 V11.3 H14.3 V3.6 H7.6 L6,1.4 H0.7 Z" Stroke="#D0FFFFFF" StrokeThickness="1.2" VerticalAlignment="Center"/>
<TextBlock x:Name="Path" Margin="12,0,12,0" MaxWidth="270" FontSize="13.5" TextTrimming="CharacterEllipsis" VerticalAlignment="Center"/><Button x:Name="Change" VerticalAlignment="Center">Change</Button></StackPanel>
<CheckBox x:Name="Auto">Start with Windows</CheckBox>'''


# ---- Bob: his sign says how far he is ----

def bob(side, buttons):
    return top("#12306F", "White", "#12306F", "#DCE8FF", 7, "#BCD0FF", "#8DB8FF",
               '<Setter Property="FontFamily" Value="Bahnschrift, Segoe UI"/><Setter Property="FontWeight" Value="Bold"/><Setter Property="FontSize" Value="44"/><Setter Property="Margin" Value="0,0,0,12"/>',
               "#D5E2FF") + f'''
<Ellipse Canvas.Left="-70" Canvas.Top="-150" Width="640" Height="800"><Ellipse.Fill><RadialGradientBrush><GradientStop Color="#2F66D0"/><GradientStop Color="#1D489C" Offset="0.55"/><GradientStop Color="#0012306F" Offset="1"/></RadialGradientBrush></Ellipse.Fill></Ellipse>
<Rectangle Canvas.Top="482" Width="{W}" Height="78" Fill="#0D2454"/><Rectangle x:Name="Rail" Canvas.Top="482" Height="3" Width="0" Fill="#7FB0FF"/>
<Canvas Canvas.Left="42" Canvas.Top="18" Width="414" Height="646" RenderTransformOrigin="0.5,0.9"><Canvas.RenderTransform><TransformGroup><RotateTransform x:Name="Lean"/><TranslateTransform x:Name="Up"/></TransformGroup></Canvas.RenderTransform>
<Image x:Name="Picture" Width="414" RenderOptions.BitmapScalingMode="HighQuality" AutomationProperties.Name="Bob, a chef, holding his blue sign"/>
<Grid Canvas.Left="13" Canvas.Top="417" Width="190" Height="105" RenderTransformOrigin="0.5,0.5"><Grid.RenderTransform><RotateTransform Angle="-3.4"/></Grid.RenderTransform>
<TextBlock x:Name="Sign" FontFamily="Bahnschrift, Segoe UI" FontWeight="Bold" FontSize="36" TextAlignment="Center" HorizontalAlignment="Center" VerticalAlignment="Center" RenderTransformOrigin="0.5,0.5" AutomationProperties.LiveSetting="Polite"><TextBlock.RenderTransform><ScaleTransform/></TextBlock.RenderTransform></TextBlock></Grid></Canvas>
<StackPanel Canvas.Left="500" Canvas.Top="84" Width="388">{side}
<StackPanel Tag="fail"><TextBlock Style="{{StaticResource H}}" Text="That did not work"/><TextBlock x:Name="Wrong" Style="{{StaticResource P}}" MaxHeight="200"/></StackPanel></StackPanel>
<Grid Canvas.Left="500" Canvas.Top="485" Width="388" Height="75">{buttons}</Grid>''' + END


def say(*lines):
    return '<Border BorderBrush="#5B95FF" BorderThickness="3,0,0,0" Padding="15,2,0,2" Margin="0,22,0,24"><StackPanel>' + "".join(
        f'<TextBlock FontFamily="Bahnschrift, Segoe UI" FontSize="16.5" Margin="0,3" Text="{t}"/>' for t in lines) + "</StackPanel></Border>"


def box(name, title, link, link_name, kind, below=""):
    return f'''<DockPanel Margin="0,17,0,6"><Button x:Name="{link_name}" DockPanel.Dock="Right" FontSize="12.5" VerticalAlignment="Bottom">{link}</Button><TextBlock FontFamily="Bahnschrift, Segoe UI" FontSize="17" Text="{title}"/></DockPanel>
<Border CornerRadius="6" Background="White" Height="42"><{kind} x:Name="{name}" Background="Transparent" BorderThickness="0" Foreground="#0E2146" CaretBrush="#0E2146" FontSize="14" Padding="10,0" VerticalContentAlignment="Center" AutomationProperties.Name="{title}"/></Border>{below}'''


BOB = bob(
    '<StackPanel Tag="ready"><TextBlock Style="{StaticResource H}" Text="Bob"/><TextBlock Style="{StaticResource P}" Text="A voice assistant for your PC. Say his name and what you need, in English or \u09ac\u09be\u0982\u09b2\u09be."/>'
    + say("\u201cBob, open YouTube.\u201d", "\u201cBob, remind me at six.\u201d", "\u201cQuit Bob.\u201d") + FOLDER + "</StackPanel>"
    + '<StackPanel Tag="work"><TextBlock Style="{StaticResource H}" Text="Setting him up"/><TextBlock x:Name="Step" Style="{StaticResource P}"/>'
    + say("Soon you can say:", "\u201cBob, open YouTube.\u201d", "\u201cBob, what is on my list?\u201d") + "</StackPanel>"
    + '<StackPanel Tag="keys"><TextBlock Style="{StaticResource H}" Text="Give him a voice"/><TextBlock Style="{StaticResource P}" Text="Bob speaks through Fish Audio. He needs these two from your account there. Without them he writes his answers."/>'
    + box("Key", "Fish Audio API key", "Open fish.audio", "Fish", "PasswordBox", '<TextBlock Margin="0,6,0,0" FontSize="12" Foreground="#B9CDF8" Text="Stored encrypted, on this PC only."/>')
    + box("Voice", "Voice ID", "Find a voice", "Voices", "TextBox", '<TextBlock x:Name="Odd" Margin="0,6,0,0" FontSize="12" Foreground="#FFD58A" TextWrapping="Wrap"/>') + "</StackPanel>"
    + '<StackPanel Tag="done"><TextBlock Style="{StaticResource H}" Text="He is ready"/><TextBlock Style="{StaticResource P}" Text="Say \u201cBob\u201d and tell him what you need. On his first start he gets his ears, 210 MB."/>'
    + say("Print Screen: talk without saying his name", "Ctrl + Alt + B: he leaves and uses no memory") + "</StackPanel>",
    '''<Button x:Name="Later" Tag="keys" HorizontalAlignment="Left" VerticalAlignment="Center">Do this later</Button><Button x:Name="Back" Tag="fail" HorizontalAlignment="Left" VerticalAlignment="Center">Back</Button>
<Button x:Name="Install" Tag="ready" IsDefault="True" Style="{StaticResource Go}" HorizontalAlignment="Right">Install Bob</Button><Button x:Name="Cancel" Tag="work" Style="{StaticResource Quiet}" HorizontalAlignment="Right">Cancel</Button><Button x:Name="Save" Tag="keys" Style="{StaticResource Go}" HorizontalAlignment="Right">Save</Button>
<Button x:Name="Start" Tag="done" Style="{StaticResource Go}" HorizontalAlignment="Right">Wake him up</Button><Button x:Name="Again" Tag="fail" Style="{StaticResource Go}" HorizontalAlignment="Right">Try again</Button>''')

BYE = bob(
    '<StackPanel Tag="ready"><TextBlock Style="{StaticResource H}" Text="Shall I go, sir?"/><TextBlock Style="{StaticResource P}" Margin="0,0,0,22" Text="This removes Bob from your PC. Your screenshots stay."/><CheckBox x:Name="Desk" IsChecked="True">Keep my settings, chat and voices</CheckBox></StackPanel>'
    '<StackPanel Tag="work"><TextBlock Style="{StaticResource H}" Text="Packing his things"/><TextBlock x:Name="Step" Style="{StaticResource P}"/></StackPanel>'
    '<StackPanel Tag="done"><TextBlock Style="{StaticResource H}" Text="Goodbye, sir"/><TextBlock Style="{StaticResource P}" Text="Bob is gone from this PC."/></StackPanel>',
    '''<Button x:Name="Install" Tag="ready" HorizontalAlignment="Left" VerticalAlignment="Center">Remove Bob</Button><Button x:Name="Back" Tag="fail" HorizontalAlignment="Left" VerticalAlignment="Center">Back</Button>
<Button x:Name="Close" Tag="ready" IsDefault="True" Style="{StaticResource Go}" HorizontalAlignment="Right">Keep Bob</Button><Button x:Name="Bye" Tag="done" Style="{StaticResource Go}" HorizontalAlignment="Right">Close</Button><Button x:Name="Again" Tag="fail" Style="{StaticResource Go}" HorizontalAlignment="Right">Try again</Button>''')
